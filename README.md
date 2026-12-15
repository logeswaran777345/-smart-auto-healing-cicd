# Smart Auto-Healing CI/CD Pipeline

A zero-cost, local-first DevOps learning project. It runs a small Python web service in Docker, checks application health, and uses a host-side monitor to restart the container when it is stopped or marked unhealthy. GitHub Actions runs tests and builds the Docker image on every push to `main`.

## Tools
- Python 3.12+
- Docker Desktop
- Git and GitHub
- GitHub Actions (free-tier usage subject to GitHub limits)

## Run locally
1. Install and start Docker Desktop.
2. Open this folder in VS Code.
3. Open the VS Code terminal in this folder.
4. Run:

   ```bash
   docker compose up -d --build
   ```

5. Open `http://localhost:8000` and `http://localhost:8000/health`.

## Start the self-healing monitor
Keep the container running. In a second terminal, run:

```bash
python auto_heal.py
```

The monitor checks the container every 10 seconds. If it is stopped or Docker reports it as unhealthy, it attempts `docker restart`.

## Test recovery
1. Leave `auto_heal.py` running.
2. In another terminal, stop the container:

   ```bash
   docker stop smart-auto-healing-app
   ```

3. Within the next check interval, the monitor should detect the stopped state and restart it.
4. Refresh `http://localhost:8000/health`.

## Run tests without Docker

```bash
python -m unittest -v
```

## Stop the project

```bash
docker compose down
```

## GitHub upload
Create a GitHub repository named `smart-auto-healing-cicd`, then from this folder run:

```bash
git init
git add .
git commit -m "Initial smart auto-healing CI/CD project"
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/smart-auto-healing-cicd.git
git push -u origin main
```

Replace `YOUR-USERNAME` with your GitHub username.

## Important notes
- This starter does not create AWS resources and does not require paid cloud services.
- GitHub Actions uses GitHub-hosted runners; free usage depends on your account/repository limits.
- This is a learning/demo implementation, not production-grade high availability. The monitor must stay running on the host machine.
## 🏗️ Project Architecture

![Smart Auto-Healing CI/CD Architecture](<Smart Auto-Healing CI_CD Pipeline (1).png>)

## 🚀 Key Features

- Automated CI/CD Pipeline
- Docker Container Deployment
- Health Monitoring
- Automatic Container Recovery
- Application Health Check API
