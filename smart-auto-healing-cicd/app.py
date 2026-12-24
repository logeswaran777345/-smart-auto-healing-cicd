
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
import time
from datetime import datetime, timezone
from urllib.parse import urlparse

STARTED_AT = time.time()
REQUEST_COUNT = 0
FAIL_HEALTH = os.getenv("FAIL_HEALTH", "false").lower() == "true"

DASHBOARD = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Sentinel Ops | DevOps Command Center</title>
<style>
*{box-sizing:border-box}
body{margin:0;background:#080d19;color:#e7edf8;font-family:Inter,Arial,sans-serif}
header{min-height:76px;padding:15px 5%;display:flex;align-items:center;justify-content:space-between;border-bottom:1px solid #202b40;background:#0d1423}
.brand{font-size:21px;font-weight:800;letter-spacing:.5px}
.brand span{color:#63a4ff}
.sub{font-size:11px;color:#8290a8;margin-top:5px}
.live{border:1px solid #245b48;background:#10291f;color:#56e5a4;border-radius:30px;padding:10px 15px;font-size:12px}
main{max-width:1250px;margin:35px auto;padding:0 24px}
.top{display:flex;justify-content:space-between;align-items:center;gap:15px;flex-wrap:wrap}
h1{font-size:28px;margin:0 0 8px}
.muted{color:#8391aa;font-size:13px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:17px;margin-top:27px}
.card,.panel{background:linear-gradient(145deg,#141f32,#101827);border:1px solid #25334b;border-radius:15px;padding:22px}
.card small{font-size:11px;letter-spacing:1px;color:#8c9bb5}
.value{font-size:29px;font-weight:750;margin-top:16px}
.green{color:#55e3a0}.blue{color:#72adff}.orange{color:#ffbd69}
.panel{margin-top:22px}
.panel h2{font-size:16px;margin:0 0 18px}
.two{display:grid;grid-template-columns:1fr 1fr;gap:18px;margin-top:22px}
.component{display:flex;justify-content:space-between;gap:12px;padding:15px 0;border-bottom:1px solid #263249;font-size:13px;color:#c2cde0}
.component:last-child{border:0}
.ok{color:#55e3a0}
.activity{padding:13px 0;border-bottom:1px solid #263249;color:#b8c5d9;font-size:13px}
.activity:last-child{border:0}
.dot{color:#55e3a0;margin-right:9px}
button{background:#1b3558;color:#a9ceff;border:1px solid #31517a;border-radius:8px;padding:9px 13px;cursor:pointer}
button:hover{background:#25466f}
a{color:#72adff}
footer{text-align:center;color:#64738c;padding:35px;font-size:12px}
@media(max-width:700px){.two{grid-template-columns:1fr}header{padding:15px 20px}main{padding:0 16px}.value{font-size:25px}}
</style>
</head>
<body>
<header>
 <div>
  <div class="brand">◈ SENTINEL <span>OPS</span></div>
  <div class="sub">SMART AUTO-HEALING & CI/CD PLATFORM</div>
 </div>
 <div class="live" id="topStatus">● CONNECTING</div>
</header>
<main>
 <div class="top">
  <div>
   <h1>Command Center</h1>
   <div class="muted">Application observability dashboard</div>
  </div>
  <div class="muted" id="updated">Waiting for telemetry...</div>
 </div>

 <div class="grid">
  <div class="card"><small>APPLICATION HEALTH</small><div class="value green" id="health">Checking</div></div>
  <div class="card"><small>PROCESS UPTIME</small><div class="value blue" id="uptime">--</div></div>
  <div class="card"><small>API RESPONSE TIME</small><div class="value orange" id="latency">--</div></div>
  <div class="card"><small>API REQUESTS</small><div class="value" id="requests">--</div></div>
 </div>

 <div class="two">
  <section class="panel">
   <h2>Infrastructure Overview</h2>
   <div class="component"><span>Python Application</span><b class="ok">● ACTIVE</b></div>
   <div class="component"><span>Docker Deployment</span><b class="ok">● CONFIGURED</b></div>
   <div class="component"><span>GitHub Repository</span><b class="ok">● CONNECTED</b></div>
   <div class="component"><span>Health API</span><b class="ok" id="apiState">● CHECKING</b></div>
   <div class="component"><span>Hosting Platform</span><b>RENDER</b></div>
  </section>
  <section class="panel">
   <h2>Runtime Information</h2>
   <div class="component"><span>Application</span><b>Sentinel Ops</b></div>
   <div class="component"><span>Environment</span><b>Production</b></div>
   <div class="component"><span>Monitoring</span><b>5 seconds</b></div>
   <div class="component"><span>Backend</span><b>Python HTTP</b></div>
   <div class="component"><span>Deployment</span><b>Docker</b></div>
  </section>
 </div>

 <section class="panel">
  <div class="top">
   <h2>Live System Activity</h2>
   <button onclick="refresh()">Refresh now ↻</button>
  </div>
  <div id="activity"><div class="activity">Connecting to monitoring API...</div></div>
 </section>

 <section class="panel">
  <h2>CI/CD Pipeline</h2>
  <div class="component"><span>Source Control</span><b class="ok">GitHub</b></div>
  <div class="component"><span>Container Build</span><b class="ok">Docker</b></div>
  <div class="component"><span>Hosting</span><b class="ok">Render</b></div>
  <div class="component"><span>Pipeline Workflow</span><b>GitHub Actions configuration</b></div>
  <p class="muted">Live workflow status is not yet connected.</p>
  <a href="https://github.com/logeswaran777345/smart-auto-healing-cicd" target="_blank" rel="noopener">View source repository ↗</a>
 </section>
</main>
<footer>Sentinel Ops · Smart Auto-Healing CI/CD · Python · Docker · GitHub</footer>

<script>
let historyItems=[];

function addActivity(message){
 const time=new Date().toLocaleTimeString();
 historyItems.unshift({time,message});
 historyItems=historyItems.slice(0,8);
 document.getElementById('activity').innerHTML=historyItems.map(x=>
 `<div class="activity"><span class="dot">●</span>${x.message}<span style="float:right;color:#7788a2">${x.time}</span></div>`
 ).join('');
}

async function refresh(){
 const start=performance.now();
 try{
  const response=await fetch('/api/status',{cache:'no-store'});
  const latency=Math.round(performance.now()-start);
  if(!response.ok)throw new Error('Health API returned '+response.status);
  const data=await response.json();

  document.getElementById('health').textContent=data.status.toUpperCase();
  document.getElementById('health').className='value '+(data.status==='healthy'?'green':'orange');
  document.getElementById('topStatus').textContent=data.status==='healthy'?'● SYSTEM HEALTHY':'● SYSTEM UNHEALTHY';
  document.getElementById('topStatus').style.color=data.status==='healthy'?'#56e5a4':'#ffbd69';
  document.getElementById('uptime').textContent=formatTime(data.uptime_seconds);
  document.getElementById('latency').textContent=latency+' ms';
  document.getElementById('requests').textContent=data.request_count;
  document.getElementById('apiState').textContent='● '+data.status.toUpperCase();
  document.getElementById('updated').textContent='Last checked: '+new Date().toLocaleTimeString();

  addActivity('Health check successful · API responded in '+latency+' ms');
 }catch(error){
  document.getElementById('health').textContent='UNAVAILABLE';
  document.getElementById('health').className='value orange';
  document.getElementById('topStatus').textContent='● CONNECTION ERROR';
  document.getElementById('activity').textContent=error.message;
 }
}

function formatTime(seconds){
 seconds=Math.floor(seconds);
 const d=Math.floor(seconds/86400);
 const h=Math.floor(seconds%86400/3600);
 const m=Math.floor(seconds%3600/60);
 const s=seconds%60;
 return d+'d '+h+'h '+m+'m '+s+'s';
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
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_HEAD(self):
        path = urlparse(self.path).path
        if path == "/":
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
        elif path in ("/health", "/api/status"):
            self.send_response(200 if not FAIL_HEALTH else 503)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.end_headers()
        else:
            self.send_response(404)
            self.end_headers()

    def do_GET(self):
        global REQUEST_COUNT
        REQUEST_COUNT += 1

        path = urlparse(self.path).path

        if path == "/":
            body = DASHBOARD.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        elif path in ("/health", "/api/status"):
            status = "unhealthy" if FAIL_HEALTH else "healthy"
            code = 503 if FAIL_HEALTH else 200

            self.send_json(code, {
                "status": status,
                "uptime_seconds": round(time.time() - STARTED_AT, 1),
                "request_count": REQUEST_COUNT,
                "timestamp": datetime.now(timezone.utc).isoformat()
            })

        elif path == "/favicon.ico":
            self.send_response(204)
            self.end_headers()

        else:
            self.send_json(404, {"error": "not found"})

    def log_message(self, format, *args):
        print("%s - %s" % (self.address_string(), format % args), flush=True)


if __name__ == "__main__":
    port = int(os.getenv("PORT", "8000"))
    print(f"Starting Sentinel Ops on port {port}", flush=True)
    ThreadingHTTPServer(("0.0.0.0", port), Handler).serve_forever()
