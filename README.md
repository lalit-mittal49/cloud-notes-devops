# CloudNotes — Simple DevOps & Cloud Computing Project (Render Free Tier)

[![CI/CD Pipeline](https://github.com/lalit-mittal49/cloud-notes-devops/actions/workflows/ci.yml/badge.svg)](https://github.com/lalit-mittal49/cloud-notes-devops/actions/workflows/ci.yml)

A beginner-friendly **Dockerized Notes & To-Do Web App** built with **FastAPI**, **PostgreSQL** (with automatic local **SQLite** fallback), **Docker**, **GitHub Actions CI/CD**, and **Render** Infrastructure as Code (`render.yaml`).

---

## Architecture Overview

```mermaid
flowchart LR
    Dev["Developer<br/>(git push)"] --> GH["GitHub Repo"]
    GH --> CI["GitHub Actions CI/CD<br/>(Ruff Lint + Pytest + Docker Build)"]
    CI -->|Push image on main| GHCR["GitHub Container Registry<br/>(ghcr.io)"]
    GH -->|Auto-deploy via Blueprint| Render["Render Web Service<br/>(Docker Container)"]
    Render <--> DB["PostgreSQL Database<br/>(Render Free / Neon Free)"]
    User["User / Browser"] <--> Render
    Monitor["UptimeRobot (Optional)"] -->|GET /health| Render
```

---

## What Each File Does (Great for Interviews!)

| File | DevOps / Cloud Concept | Purpose |
|---|---|---|
| `app/main.py` | API & Health Checks | FastAPI CRUD endpoints (`/api/notes`) + `/health` check for cloud probes |
| `app/config.py` | 12-Factor App Config | Reads `DATABASE_URL`, `APP_ENV`, `APP_VERSION` from environment variables |
| `app/database.py` | Data Persistence | Uses **PostgreSQL** in the cloud, **SQLite** locally if `DATABASE_URL` is empty |
| `static/index.html` | Simple Frontend | Clean UI served directly by FastAPI (shows live `/health` status pill) |
| `Dockerfile` | Containerization | Builds a slim, non-root Python 3.11 container respecting Render's `$PORT` |
| `.dockerignore` | Build Hygiene | Keeps secrets, `.git`, tests, and caches out of the Docker image |
| `docker-compose.yml` | Local Multi-Container | Runs the web app + real **PostgreSQL 16** locally with one command |
| `render.yaml` | Infrastructure as Code | **Render Blueprint** that provisions both the Docker Web Service and Postgres DB |
| `.github/workflows/ci.yml` | CI/CD Pipeline | Runs lint (`ruff`), tests (`pytest`), builds the Docker image, and pushes to GHCR on `main` |
| `tests/test_app.py` | Automated Testing | Tests health check, CRUD lifecycle, validation, and URL normalization |

---

## 1. Run Locally (No Docker Needed)

```powershell
# 1. Create and activate virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2. Install dependencies
pip install -r requirements-dev.txt

# 3. Start the server (uses local SQLite automatically)
uvicorn app.main:app --reload
```

Open:
- App UI: http://localhost:8000
- Interactive API docs (Swagger): http://localhost:8000/docs
- Health endpoint: http://localhost:8000/health

Run tests & linter anytime:
```powershell
ruff check app tests
pytest -v
```

---

## 2. Run Locally with Docker Compose (Optional)

If you have **Docker Desktop** installed, you can run the exact cloud setup (app + PostgreSQL 16) locally:

```powershell
docker compose up --build
```

Stop everything with:
```powershell
docker compose down
```

---

## 3. Push to GitHub & Watch CI/CD Run

```powershell
git init
git add .
git commit -m "Initial commit: CloudNotes DevOps project"
git branch -M main
git remote add origin https://github.com/lalit-mittal49/cloud-notes-devops.git
git push -u origin main
```

Go to your GitHub repo's **Actions** tab — you will see two automated jobs run:
1. **Lint & Run Tests** (`ruff` + `pytest`)
2. **Build Docker Image** (verifies `Dockerfile` builds and pushes image to **GitHub Container Registry**)

---

## 4. Deploy to Render (Free Tier)

### Option A — One-Click Blueprint (`render.yaml`, Recommended!)
1. Sign up / log in at [https://dashboard.render.com](https://dashboard.render.com) (using GitHub is easiest).
2. Click **New +** → **Blueprint**.
3. Select your `cloud-notes-devops` GitHub repository.
4. Render reads `render.yaml` and creates:
   - `cloudnotes-db` (Free PostgreSQL database)
   - `cloudnotes-app` (Free Docker Web Service with `DATABASE_URL` wired automatically)
5. Click **Apply** and wait ~2–3 minutes for the build to finish.
6. Open your live `https://cloudnotes-app.onrender.com` URL! The status pill in the top-right should show:
   `production · postgresql · v1.0.0` with a green dot.

### Option B — Manual Web Service + Forever-Free Neon Postgres
> **Important Free-Tier Note:** Render's free PostgreSQL database expires after **30 days**. If you want your project to stay live forever for free, use **Neon** ([https://neon.tech](https://neon.tech)) instead of Render Postgres!

1. Create a free database on [Neon](https://neon.tech) and copy the connection string (`postgresql://...`).
2. In Render, click **New +** → **Web Service** → select your GitHub repo.
3. Choose:
   - **Language / Runtime:** `Docker`
   - **Instance Type:** `Free`
   - **Health Check Path:** `/health`
4. Add Environment Variables:
   - `DATABASE_URL` = *(paste your Neon connection string)*
   - `APP_ENV` = `production`
   - `APP_VERSION` = `1.0.0`
5. Click **Create Web Service**. No code changes needed!

### Good to Know About Render Free Tier
- Free web services **spin down after 15 minutes of inactivity**. The first request after sleep takes ~30–50 seconds to wake up.
- Optional bonus: add your `/health` URL to [UptimeRobot](https://uptimerobot.com) (free) to monitor availability and get email alerts if your app goes down.

---

## 5. Common Interview Questions About This Project

1. **Why did you use Docker?**
   So the app runs identically on my laptop, in GitHub Actions, and on Render — solving the "it works on my machine" problem.
2. **Why do you copy `requirements.txt` before `app/` in the `Dockerfile`?**
   To leverage Docker layer caching. Dependencies only re-install when `requirements.txt` changes, making rebuilds much faster.
3. **Why is there a non-root user (`appuser`) in the `Dockerfile`?**
   Security best practice (principle of least privilege) so a vulnerability inside the app doesn't grant root access inside the container.
4. **How do you handle secrets like database passwords?**
   Never committed to Git. Passed at runtime via environment variables (`DATABASE_URL`), wired securely by Render (`fromDatabase`).
5. **What is `render.yaml`?**
   Infrastructure as Code (IaC). Instead of clicking around in the Render dashboard, the service and database are defined declaratively in Git.
6. **What does the `/health` endpoint do?**
   Verifies the app AND database are reachable (`SELECT 1`). Render and Docker use it to know whether the container is ready or unhealthy.
7. **What happens when you push new code to `main`?**
   GitHub Actions runs linting, unit tests, and builds/pushes the Docker image to GHCR. Render automatically pulls the latest commit, rebuilds the container, checks `/health`, and swaps traffic over.
