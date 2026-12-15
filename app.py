from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
import time

STARTED_AT = time.time()
FAIL_HEALTH = os.getenv("FAIL_HEALTH", "false").lower() == "true"

class Handler(BaseHTTPRequestHandler):
    def send_json(self, status, payload):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/health":
            if FAIL_HEALTH:
                self.send_json(503, {"status": "unhealthy"})
            else:
                self.send_json(200, {"status": "healthy", "uptime_seconds": round(time.time() - STARTED_AT, 1)})
        elif self.path == "/":
            self.send_json(200, {
                "project": "Smart Auto-Healing CI/CD Pipeline",
                "message": "Application is running",
                "health_endpoint": "/health"
            })
        else:
            self.send_json(404, {"error": "not found"})

    def log_message(self, format, *args):
        print("%s - %s" % (self.address_string(), format % args), flush=True)

if __name__ == "__main__":
    port = int(os.getenv("PORT", "8000"))
    print(f"Starting app on port {port}", flush=True)
    HTTPServer(("0.0.0.0", port), Handler).serve_forever()
