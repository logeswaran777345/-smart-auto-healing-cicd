# Smart Auto-Healing CI/CD Pipeline

An automated DevOps project that combines Python, Docker, GitHub Actions, application health monitoring, and automatic container recovery.

## Project Overview

This project monitors a Dockerized Python web application and attempts automatic recovery when the container stops or becomes unhealthy.

GitHub Actions automatically runs unit tests and builds the Docker image whenever code is pushed to the `main` branch.

## Architecture

![Project Architecture](Smart%20Auto-Healing%20CI_CD%20Pipeline%20(1).png)

## Technology Stack

- Python 3.12+
- Docker & Docker Compose
- Git & GitHub
- GitHub Actions
- REST API
- PowerShell

## Key Features

- Automated CI pipeline
- Docker containerization
- Application health monitoring
- Automatic container restart
- Unit testing
- Recovery status logging

## Run Locally

Start Docker Desktop and run:

```bash
docker compose up -d --build
```

Application:

http://localhost:8001

Health endpoint:

http://localhost:8001/health

## Start Auto-Healing Monitor

Open another terminal:

```bash
python auto_heal.py
```

The monitor checks container status every 10 seconds.

## Failure Recovery Test

Stop the application container:

```bash
docker stop smart-auto-healing-app
```

The running host-side monitor detects the stopped container and attempts to restart it.

Verify:

```bash
docker ps
```

Check application health:

http://localhost:8001/health

## Run Unit Tests

```bash
python -m unittest -v
```

## Stop Application

```bash
docker compose down
```

## Repository

GitHub: https://github.com/logeswaran777345/smart-auto-healing-cicd

## Project Scope


This is a zero-cost, local-first DevOps implementation. It does not provision AWS resources or require paid cloud infrastructure.

The host-side monitoring script must remain running for automatic recovery. This implementation is intended as a portfolio and learning project, not production-grade high availability.

## Developed Using

Python | Docker | GitHub Actions | DevOps
<<<<<<< HEAD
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
=======
This is a zero-cost, local-first DevOps implementation. It does not provision AWS resources or require paid cloud infrastructure.

The host-side monitoring script must remain running for automatic recovery. This implementation is intended as a portfolio and learning project, not production-grade high availability.

## Developed Using

Python | Docker | GitHub Actions | DevOps
>>>>>>> 2122a01 (Finalize professional project documentation)
