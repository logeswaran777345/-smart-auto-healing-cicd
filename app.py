
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
import time
from datetime import datetime, timezone

STARTED_AT = time.time()
FAIL_HEALTH = os.getenv("FAIL_HEALTH", "false").lower() == "true"

DASHBOARD = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Smart Auto-Healing | DevOps Dashboard</title>
<style>
*{box-sizing:border-box}
body{margin:0;background:#0b1020;color:#e8edf7;font-family:Arial,sans-serif}
header{padding:25px 7%;border-bottom:1px solid #263149;display:flex;justify-content:space-between;align-items:center}
h1{font-size:22px;margin:0}
header p{color:#8996ad;margin:7px 0 0;font-size:13px}
main{max-width:1100px;margin:40px auto;padding:0 22px}
.heading{display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:15px}
.heading h2{font-size:27px;margin:0}
.muted{color:#8b98af;font-size:13px}
.status{background:#102c27;color:#53e0a0;padding:10px 15px;border-radius:20px;font-size:13px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:18px;margin-top:28px}
.card{background:#141d31;border:1px solid #283550;border-radius:14px;padding:23px}
.card small{color:#91a0ba;font-size:13px}
.value{font-size:27px;font-weight:bold;margin-top:16px}
.green{color:#53e0a0}
.blue{color:#70a9ff}
.section{margin-top:28px;background:#141d31;border:1px solid #283550;border-radius:14px;padding:24px}
.section h3{margin-top:0}
.item{padding:13px 0;border-bottom:1px solid #283550;color:#b9c5d9;font-size:14px}
.item:last-child{border:0}
footer{text-align:center;color:#73819a;padding:35px;font-size:12px}
</style>
</head>
<body>
<header>
<div>
<h1>⚡ Smart Auto-Healing</h1>
<p>CI/CD & Infrastructure Monitoring</p>
</div>
<div class="status" id="topStatus">● Connecting...</div>
</header>
<main>
<div class="heading">
<div>
<h2>System Overview</h2>
<p class="muted">Live application health monitoring</p>
</div>
<p class="muted" id="updated">Waiting for data...</p>
</div>
<div class="grid">
<div class="card">
<small>APPLICATION STATUS</small>
<div class="value green" id="health">Checking...</div>
</div>
<div class="card">
<small>APPLICATION UPTIME</small>
<div class="value blue" id="uptime">--</div>
</div>
<div class="card">
<small>HEALTH ENDPOINT</small>
<div class="value">/health</div>
</div>
<div class="card">
<small>MONITORING INTERVAL</small>
<div class="value">10 sec</div>
</div>
</div>
<div class="section">
<h3>Infrastructure Components</h3>
<div class="item">● Python HTTP Application — Active when health check succeeds</div>
<div class="item">● Docker Container — Managed through Docker Compose</div>
<div class="item">● Auto-Healing Monitor — Host-side recovery script</div>
<div class="item">● GitHub Actions — CI workflow configured</div>
</div>
<div class="section">
<h3>Live Activity</h3>
<div class="item" id="activity">Connecting to health API...</div>
</div>
</main>
<footer>Smart Auto-Healing CI/CD Pipeline | Python • Docker • GitHub Actions</footer>
<script>
async function refresh(){
 try{
  const response=await fetch('/api/status');
  if(!response.ok) throw new Error('Health API unavailable');
  const data=await response.json();
  document.getElementById('health').textContent=data.status.toUpperCase();
  document.getElementById('health').className='value '+(data.status==='healthy'?'green':'');
  document.getElementById('topStatus').textContent=data.status==='healthy'?'● SYSTEM HEALTHY':'● SYSTEM UNHEALTHY';
  document.getElementById('uptime').textContent=data.uptime_seconds+' sec';
  document.getElementById('updated').textContent='Last updated: '+new Date().toLocaleTimeString();
  document.getElementById('activity').textContent=data.status==='healthy'?'Application health check successful.':'Application health check failed.';
 }catch(error){
  document.getElementById('health').textContent='UNAVAILABLE';
  document.getElementById('topStatus').textContent='● CONNECTION ERROR';
  document.getElementById('activity').textContent=error.message;
 }
}
refresh();
setInterval(refresh,5000);
</script>
</body>
</html>"""

class Handler(BaseHTTPRequestHandler):
    def send_json(self, status, payload):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/":
            body = DASHBOARD.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        elif self.path in ("/health", "/api/status"):
            status = "unhealthy" if FAIL_HEALTH else "healthy"
            code = 503 if FAIL_HEALTH else 200
            self.send_json(code, {
                "status": status,
                "uptime_seconds": round(time.time() - STARTED_AT, 1),
                "timestamp": datetime.now(timezone.utc).isoformat()
            })

        else:
            self.send_json(404, {"error": "not found"})

    def log_message(self, format, *args):
        print("%s - %s" % (self.address_string(), format % args), flush=True)

if __name__ == "__main__":
    port = int(os.getenv("PORT", "8000"))
    print(f"Starting app on port {port}", flush=True)
    HTTPServer(("0.0.0.0", port), Handler).serve_forever()
