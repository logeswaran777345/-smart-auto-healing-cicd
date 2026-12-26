from fastapi.testclient import TestClient
from unittest.mock import patch
from api import app

client = TestClient(app)

def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}

def test_login_rejects_invalid_credentials():
    with patch("api.get_connection") as mock_connection:
        mock_db = mock_connection.return_value.__enter__.return_value
        mock_db.execute.return_value.fetchone.return_value = None

        response = client.post(
            "/api/auth/login",
            json={
                "email": "invalid-user@example.com",
                "password": "WrongPassword123!"
            }
        )

    assert response.status_code == 401
