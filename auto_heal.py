"""Simple local Docker self-healing monitor. Run this on the host machine."""
import subprocess
import time
import sys

CONTAINER = "smart-auto-healing-app"
CHECK_INTERVAL_SECONDS = 10

def docker(*args):
    return subprocess.run(
        ["docker", *args],
        capture_output=True, text=True, check=False
    )

def main():
    print(f"Monitoring container: {CONTAINER}")
    print("Press Ctrl+C to stop.")
    while True:
        result = docker("inspect", "--format", "{{.State.Status}}|{{if .State.Health}}{{.State.Health.Status}}{{else}}no-healthcheck{{end}}", CONTAINER)
        if result.returncode != 0:
            print("Container not found. Start it with: docker compose up -d")
        else:
            parts = result.stdout.strip().split("|", 1)
            state = parts[0]
            health = parts[1] if len(parts) > 1 else "unknown"
            print(f"Container state={state}, health={health}")
            if state != "running" or health == "unhealthy":
                print("Issue detected. Attempting automatic restart...")
                restarted = docker("restart", CONTAINER)
                if restarted.returncode == 0:
                    print("Recovery action completed.")
                else:
                    print("Restart failed:", restarted.stderr.strip())
        time.sleep(CHECK_INTERVAL_SECONDS)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nMonitor stopped.")
        sys.exit(0)
