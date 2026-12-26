import os
import smtplib
from email.message import EmailMessage
from dotenv import load_dotenv
import psycopg
from psycopg.rows import dict_row
import time
import threading
from pathlib import Path
from datetime import datetime, timezone
from urllib.parse import urlparse
from contextlib import asynccontextmanager

import requests
from apscheduler.schedulers.background import BackgroundScheduler
from fastapi import FastAPI, HTTPException, Depends
from fastapi.responses import HTMLResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field

from security import (
    hash_password,
    verify_password,
    create_access_token,
    decode_access_token
)

load_dotenv(Path(__file__).parent / ".env")
# DATABASE
DATABASE_URL = os.getenv("DATABASE_URL")
NEON_HOSTADDR = os.getenv("NEON_HOSTADDR")

scheduler = BackgroundScheduler()
monitor_lock = threading.Lock()
bearer_scheme = HTTPBearer(auto_error=False)


class DatabaseConnection:
    def __init__(self, connection):
        self.connection = connection

    def __enter__(self):
        self.connection.__enter__()
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return self.connection.__exit__(exc_type, exc_value, traceback)

    def execute(self, query, params=()):
        return self.connection.execute(
            query.replace("?", "%s"),
            params
        )


def get_connection():
    if not DATABASE_URL:
        raise RuntimeError("DATABASE_URL is not configured")

    options = {
        "row_factory": dict_row,
        "connect_timeout": 15,
    }

    if NEON_HOSTADDR:
        options["hostaddr"] = NEON_HOSTADDR

    return DatabaseConnection(
        psycopg.connect(DATABASE_URL, **options)
    )


def init_db():
    with get_connection() as db:
        for table in ("clients", "users", "monitored_sites", "incidents"):
            db.execute(f"SELECT 1 FROM {table} LIMIT 0")


def send_site_alert(site, status, message):
    smtp_email = os.getenv("SMTP_EMAIL")
    smtp_password = os.getenv("SMTP_PASSWORD")

    if not smtp_email or not smtp_password:
        print("Email alert skipped: SMTP credentials missing")
        return False

    with get_connection() as db:
        client = db.execute(
            "SELECT company_name, email FROM clients WHERE id = ?",
            (site["client_id"],)
        ).fetchone()

    if not client:
        print("Email alert skipped: Client not found")
        return False

    subject = f"Sentinel Ops: Website {status} - {site['name']}"

    email = EmailMessage()
    email["Subject"] = subject
    email["From"] = smtp_email
    email["To"] = client["email"]

    email.set_content(
        f"""
Sentinel Ops Website Monitoring Alert

Company: {client['company_name']}
Website: {site['name']}
URL: {site['url']}
Status: {status}
Details: {message}

This is an automatic notification from Sentinel Ops.
"""
    )

    try:
        with smtplib.SMTP(
            os.getenv("SMTP_HOST", "smtp.gmail.com"),
            int(os.getenv("SMTP_PORT", "587")),
            timeout=15
        ) as server:
            server.starttls()
            server.login(smtp_email, smtp_password)
            server.send_message(email)

        print(f"Email alert sent: {site['name']} - {status}")
        return True

    except Exception as error:
        print(f"Email alert failed: {error}")
        return False



# AUTHENTICATION
def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme)
):
    if not credentials:
        raise HTTPException(
            status_code=401,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"}
        )

    try:
        payload = decode_access_token(credentials.credentials)
        user_id = int(payload["sub"])
    except Exception:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired login token",
            headers={"WWW-Authenticate": "Bearer"}
        )

    with get_connection() as db:
        user = db.execute(
            """
            SELECT id, client_id, name, email, role
            FROM users WHERE id = ?
            """,
            (user_id,)
        ).fetchone()

    if not user:
        raise HTTPException(401, "User account not found")

    if user["role"] != payload.get("role"):
        raise HTTPException(401, "Invalid user token")

    if user["client_id"] != payload.get("client_id"):
        raise HTTPException(401, "Invalid user token")

    return dict(user)


def require_super_admin(user=Depends(get_current_user)):
    if user["role"] != "super_admin":
        raise HTTPException(403, "Super Admin access required")
    return user


def get_accessible_site(site_id, user):
    with get_connection() as db:
        site = db.execute(
            "SELECT * FROM monitored_sites WHERE id = ?",
            (site_id,)
        ).fetchone()

    if not site:
        raise HTTPException(404, "Website not found")

    if (
        user["role"] == "client_admin"
        and site["client_id"] != user["client_id"]
    ):
        raise HTTPException(403, "Access to this website is forbidden")

    return site

# WEBSITE CHECK
def check_website(site):
    status = "UP"
    message = ""

    try:
        response = requests.get(
            site["url"],
            timeout=10,
            allow_redirects=True
        )

        if response.status_code >= 400:
            status = "DOWN"
            message = f"HTTP Error: {response.status_code}"
        else:
            message = f"HTTP {response.status_code}"

    except requests.RequestException as error:
        status = "DOWN"
        message = str(error)[:500]

    status_changed = False

    with get_connection() as db:
        previous = db.execute(
            """
            SELECT status
            FROM incidents
            WHERE site_id = ?
            ORDER BY id DESC
            LIMIT 1
            """,
            (site["id"],)
        ).fetchone()

        if previous is None or previous["status"] != status:
            db.execute(
                """
                INSERT INTO incidents (site_id, status, message)
                VALUES (?, ?, ?)
                """,
                (site["id"], status, message)
            )

            if previous is not None:
                status_changed = True

    if status_changed:
        send_site_alert(site, status, message)

    return {
        "site_id": site["id"],
        "status": status,
        "message": message
    }
# AUTOMATIC MONITORING
def automatic_monitor():
    if not monitor_lock.acquire(blocking=False):
        return

    try:
        with get_connection() as db:
            sites = db.execute(
                """
                SELECT * FROM monitored_sites
                WHERE is_active = 1
                """
            ).fetchall()

        for site in sites:
            try:
                check_website(site)
            except Exception as error:
                print(
                    f"Monitoring error for site {site['id']}: {error}"
                )

    finally:
        monitor_lock.release()


# APPLICATION LIFESPAN
@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()

    scheduler.add_job(
        automatic_monitor,
        trigger="interval",
        seconds=10,
        id="automatic_monitor",
        max_instances=1,
        coalesce=True,
        replace_existing=True
    )

    scheduler.start()
    print("Sentinel Ops automatic monitoring started: 10 seconds")

    try:
        yield
    finally:
        scheduler.shutdown(wait=False)


app = FastAPI(
    title="Sentinel Ops",
    description="Secure Multi-Client Website Monitoring Platform",
    version="3.0.0",
    lifespan=lifespan
)


# REQUEST MODELS
class LoginRequest(BaseModel):
    email: str
    password: str


class ClientCreate(BaseModel):
    company_name: str = Field(min_length=2, max_length=120)
    email: str = Field(min_length=5, max_length=254)


class SiteCreate(BaseModel):
    client_id: int
    name: str = Field(min_length=2, max_length=120)
    url: str = Field(min_length=8, max_length=500)


class ClientAdminCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    email: str = Field(min_length=5, max_length=254)
    password: str = Field(min_length=12, max_length=128)


# HOME
@app.get("/", response_class=HTMLResponse)
def home():
    dashboard_path = Path(__file__).parent / "dashboard.html"
    return HTMLResponse(
        content=dashboard_path.read_text(encoding="utf-8")
    )

# HEALTH
@app.get("/health")
def health():
    return {"status": "healthy"}


# LOGIN
@app.post("/api/auth/login")
def login(data: LoginRequest):
    email = data.email.strip().lower()

    with get_connection() as db:
        user = db.execute(
            """
            SELECT id, client_id, name, email,
                   password_hash, role
            FROM users WHERE email = ?
            """,
            (email,)
        ).fetchone()

    if not user or not verify_password(
        data.password, user["password_hash"]
    ):
        raise HTTPException(401, "Invalid email or password")

    token = create_access_token(
        user_id=user["id"],
        role=user["role"],
        client_id=user["client_id"]
    )

    return {
        "message": "Login successful",
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "id": user["id"],
            "name": user["name"],
            "email": user["email"],
            "role": user["role"],
            "client_id": user["client_id"]
        }
    }


# CURRENT USER
@app.get("/api/auth/me")
def current_user(user=Depends(get_current_user)):
    return {"user": user}


# CREATE CLIENT - SUPER ADMIN ONLY
@app.post("/api/clients", status_code=201)
def create_client(
    client: ClientCreate,
    user=Depends(require_super_admin)
):
    name = client.company_name.strip()
    email = client.email.strip().lower()

    if not name:
        raise HTTPException(400, "Company name required")

    if "@" not in email or "." not in email.split("@")[-1]:
        raise HTTPException(400, "Invalid email address")

    try:
        with get_connection() as db:
            cursor = db.execute(
                """
                INSERT INTO clients (company_name, email)
                VALUES (?, ?) RETURNING id
                """,
                (name, email)
            )

            return {
                "message": "Client registered successfully",
                "client_id": cursor.fetchone()["id"],
                "company_name": name,
                "email": email
            }

    except psycopg.IntegrityError:
        raise HTTPException(409, "Email already registered")


# LIST CLIENTS - SUPER ADMIN ONLY
@app.get("/api/clients")
def list_clients(user=Depends(require_super_admin)):
    with get_connection() as db:
        rows = db.execute(
            """
            SELECT id, company_name, email, created_at
            FROM clients ORDER BY id DESC
            """
        ).fetchall()

        return {
            "total": len(rows),
            "clients": [dict(row) for row in rows]
        }


# CREATE CLIENT ADMIN - SUPER ADMIN ONLY
@app.post("/api/clients/{client_id}/admins", status_code=201)
def create_client_admin(
    client_id: int,
    data: ClientAdminCreate,
    user=Depends(require_super_admin)
):
    email = data.email.strip().lower()
    name = data.name.strip()

    if "@" not in email or "." not in email.split("@")[-1]:
        raise HTTPException(400, "Invalid email address")

    try:
        password_hash = hash_password(data.password)
    except ValueError as error:
        raise HTTPException(400, str(error))

    with get_connection() as db:
        client = db.execute(
            "SELECT id FROM clients WHERE id = ?",
            (client_id,)
        ).fetchone()

        if not client:
            raise HTTPException(404, "Client not found")

        try:
            cursor = db.execute(
                """
                INSERT INTO users
                (client_id, name, email, password_hash, role)
                VALUES (?, ?, ?, ?, 'client_admin') RETURNING id
                """,
                (client_id, name, email, password_hash)
            )

            return {
                "message": "Client Admin created successfully",
                "user_id": cursor.fetchone()["id"],
                "client_id": client_id,
                "role": "client_admin"
            }

        except psycopg.IntegrityError:
            raise HTTPException(409, "User email already registered")


# CREATE WEBSITE
@app.post("/api/sites", status_code=201)
def create_site(
    site: SiteCreate,
    user=Depends(get_current_user)
):
    name = site.name.strip()
    url = site.url.strip()
    parsed = urlparse(url)

    if (
        parsed.scheme not in ("http", "https")
        or not parsed.hostname
        or parsed.username
        or parsed.password
    ):
        raise HTTPException(400, "Valid HTTP/HTTPS URL required")

    if (
        user["role"] == "client_admin"
        and site.client_id != user["client_id"]
    ):
        raise HTTPException(403, "Cannot register websites for another client")

    with get_connection() as db:
        client = db.execute(
            "SELECT id FROM clients WHERE id = ?",
            (site.client_id,)
        ).fetchone()

        if not client:
            raise HTTPException(404, "Client not found")

        cursor = db.execute(
            """
            INSERT INTO monitored_sites (client_id, name, url)
            VALUES (?, ?, ?) RETURNING id
            """,
            (site.client_id, name, url)
        )

        return {
            "message": "Website registered successfully",
            "site_id": cursor.fetchone()["id"],
            "client_id": site.client_id,
            "name": name,
            "url": url
        }


# LIST WEBSITES
@app.get("/api/sites")
def list_sites(
    client_id: int | None = None,
    user=Depends(get_current_user)
):
    with get_connection() as db:
        if user["role"] == "client_admin":
            rows = db.execute(
                """
                SELECT * FROM monitored_sites
                WHERE client_id = ? ORDER BY id DESC
                """,
                (user["client_id"],)
            ).fetchall()
        elif client_id is None:
            rows = db.execute(
                "SELECT * FROM monitored_sites ORDER BY id DESC"
            ).fetchall()
        else:
            rows = db.execute(
                """
                SELECT * FROM monitored_sites
                WHERE client_id = ? ORDER BY id DESC
                """,
                (client_id,)
            ).fetchall()

        return {
            "total": len(rows),
            "sites": [dict(row) for row in rows]
        }


# MANUAL WEBSITE CHECK
@app.post("/api/monitor/{site_id}")
def monitor_website(
    site_id: int,
    user=Depends(get_current_user)
):
    site = get_accessible_site(site_id, user)

    if not site["is_active"]:
        raise HTTPException(400, "Website is inactive")

    return check_website(site)


# MONITORING HISTORY
@app.get("/api/incidents")
def list_incidents(
    site_id: int | None = None,
    user=Depends(get_current_user)
):
    with get_connection() as db:
        if user["role"] == "client_admin":
            if site_id is not None:
                site = get_accessible_site(site_id, user)

                rows = db.execute(
                    """
                    SELECT * FROM incidents
                    WHERE site_id = ?
                    ORDER BY id DESC LIMIT 500
                    """,
                    (site_id,)
                ).fetchall()
            else:
                rows = db.execute(
                    """
                    SELECT i.* FROM incidents i
                    JOIN monitored_sites s ON s.id = i.site_id
                    WHERE s.client_id = ?
                    ORDER BY i.id DESC LIMIT 500
                    """,
                    (user["client_id"],)
                ).fetchall()

        elif site_id is None:
            rows = db.execute(
                """
                SELECT * FROM incidents
                ORDER BY id DESC LIMIT 500
                """
            ).fetchall()
        else:
            rows = db.execute(
                """
                SELECT * FROM incidents
                WHERE site_id = ?
                ORDER BY id DESC LIMIT 500
                """,
                (site_id,)
            ).fetchall()

        return {
            "total": len(rows),
            "incidents": [dict(row) for row in rows]
        }


# LATEST WEBSITE STATUS
@app.get("/api/status")
def monitoring_status(user=Depends(get_current_user)):
    with get_connection() as db:
        if user["role"] == "client_admin":
            rows = db.execute(
                """
                SELECT s.id AS site_id, s.client_id, s.name, s.url,
                       i.status, i.message, i.created_at
                FROM monitored_sites s
                LEFT JOIN incidents i ON i.id = (
                    SELECT MAX(id) FROM incidents
                    WHERE site_id = s.id
                )
                WHERE s.is_active = 1 AND s.client_id = ?
                ORDER BY s.id
                """,
                (user["client_id"],)
            ).fetchall()
        else:
            rows = db.execute(
                """
                SELECT s.id AS site_id, s.client_id, s.name, s.url,
                       i.status, i.message, i.created_at
                FROM monitored_sites s
                LEFT JOIN incidents i ON i.id = (
                    SELECT MAX(id) FROM incidents
                    WHERE site_id = s.id
                )
                WHERE s.is_active = 1
                ORDER BY s.id
                """
            ).fetchall()

        return {
            "monitoring_interval_seconds": 10,
            "total_sites": len(rows),
            "sites": [dict(row) for row in rows]
        }


# PUBLIC STATUS PAGE
@app.get("/status", response_class=HTMLResponse)
def public_status_page():
    status_path = Path(__file__).parent / "status.html"
    return HTMLResponse(
        content=status_path.read_text(encoding="utf-8")
    )
