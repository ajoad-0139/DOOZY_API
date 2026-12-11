<div align="center">

# Doozy API

**The REST backend for [Doozy](https://github.com/ajoad-0139/DOOZY), a friendly task manager.**

![Python](https://img.shields.io/badge/Python-3.12+-3776AB?logo=python&logoColor=white)
![Django](https://img.shields.io/badge/Django-6.1-092E20?logo=django&logoColor=white)
![DRF](https://img.shields.io/badge/DRF-3.18-A30000)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white)

</div>

---

## Table of Contents

- [About](#about)
- [Features](#features)
- [Tech Stack](#tech-stack)
- [Quick Start](#quick-start)
- [Manual Setup](#manual-setup)
- [Configuration](#configuration)
- [The `run.sh` Helper](#the-runsh-helper)
- [API Reference](#api-reference)
- [Project Structure](#project-structure)
- [How Authentication Works](#how-authentication-works)
- [Testing](#testing)
- [Production Checklist](#production-checklist)
- [Troubleshooting](#troubleshooting)
---

## About

Doozy API is a Django REST Framework service that powers the Doozy web app. It handles user registration and login, and lets each user create, filter, update and delete their own tasks. Authentication uses short-lived JWTs stored in **HttpOnly cookies**, so the frontend never touches a token directly.

The matching frontend lives in a separate repository: [ajoad-0139/DOOZY](https://github.com/ajoad-0139/DOOZY).

## Features

- **Cookie-based JWT auth**: register, log in, refresh and log out, with refresh-token rotation and blacklisting.
- **Per-user tasks**: every query is scoped to the signed-in user, so one user can never read or change another user's tasks.
- **Rich filtering**: by status, priority, category, title search and date range, plus `today` and `missed` shortcuts and sorting.
- **Consistent responses**: every success and error uses the same JSON envelope.
- **Data integrity**: a database-level check constraint ensures a task never ends before it starts.
- **Layered code**: views handle HTTP, serializers validate, and a service layer holds business logic.

## Tech Stack

| Area             | Technology                                                       |
| ---------------- | ---------------------------------------------------------------- |
| Language         | Python 3.12+                                                     |
| Framework        | Django 6.1, Django REST Framework 3.18                           |
| Authentication   | `djangorestframework-simplejwt` (with token blacklist)           |
| Database         | PostgreSQL 16 (via `psycopg` 3), run with Docker Compose         |
| Configuration    | `django-environ`                                                 |
| Cross-origin     | `django-cors-headers`                                            |

## Quick Start

**Prerequisites:** Python 3.12+, and Docker with Compose (for the database).

```bash
git clone https://github.com/ajoad-0139/DOOZY_API.git
cd DOOZY_API
chmod +x run.sh
./run.sh
```

On the first run, `run.sh` will:

1. create `.env` from `.env.example` (review it, then re-run if you change anything),
2. create a `.venv` virtualenv and install `requirements.txt`,
3. start PostgreSQL in Docker and wait until it is healthy,
4. apply migrations,
5. start the dev server at **http://127.0.0.1:8000**.

Check that it is up:

```bash
curl -i http://127.0.0.1:8000/api/v1/auth/me
# 401 Unauthorized is expected until you log in
```

Then point the frontend at it with `NEXT_PUBLIC_DOOZY_API_BASE_URL=http://localhost:8000/api/v1`.

## Manual Setup

Prefer to do it by hand, or don't want Docker? These are the same steps `run.sh` performs.

```bash
# 1. Environment file
cp .env.example .env

# 2. Virtualenv and dependencies
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 3. Database: either use the bundled container...
docker compose up -d --wait db
#    ...or point DB_* in .env at your own PostgreSQL server.

# 4. Migrate and run
python manage.py migrate
python manage.py runserver
```

## Configuration

Settings are read from `.env` (git-ignored). Copy `.env.example` to get started.

| Variable      | Required | Default     | Description                              |
| ------------- | :------: | ----------- | ---------------------------------------- |
| `DB_NAME`     |   Yes    | —           | PostgreSQL database name                 |
| `DB_USER`     |   Yes    | —           | PostgreSQL user                          |
| `DB_PASSWORD` |   Yes    | —           | PostgreSQL password                      |
| `DB_HOST`     |    No    | `localhost` | PostgreSQL host                          |
| `DB_PORT`     |    No    | `5432`      | PostgreSQL port                          |
| `ALLOWED_HOSTS` |  No    | `localhost,127.0.0.1,[::1]` | Comma-separated hostnames the API may serve, e.g. `api.example.com,www.example.com` |

Because the file is called `.env`, Docker Compose also reads `DB_NAME`, `DB_USER`, `DB_PASSWORD` and `DB_PORT` from it to configure the database container, so the app and the container always agree.

> **Heads up:** `SECRET_KEY`, `DEBUG` and the CORS/CSRF origins are currently hard-coded in `core/settings.py` for local development. See the [Production Checklist](#production-checklist) before deploying.

## The `run.sh` Helper

`run.sh` is a small, idempotent wrapper around the setup steps. It is safe to run repeatedly: it skips work that is already done and reinstalls dependencies only when `requirements.txt` changes.

| Command                        | What it does                                              |
| ------------------------------ | --------------------------------------------------------- |
| `./run.sh` or `./run.sh start` | Full setup, then run the dev server                       |
| `./run.sh setup`               | Setup only (env file, venv, database, migrations)         |
| `./run.sh test [args]`         | Run the test suite                                        |
| `./run.sh superuser`           | Create a Django admin superuser                           |
| `./run.sh manage <args>`       | Run any `manage.py` command, e.g. `./run.sh manage shell` |
| `./run.sh stop`                | Stop the Docker containers (data is kept)                 |
| `./run.sh help`                | Show usage                                                |

Optional environment variables:

| Variable     | Default     | Purpose                                             |
| ------------ | ----------- | --------------------------------------------------- |
| `API_HOST`   | `127.0.0.1` | Address the dev server binds to                     |
| `API_PORT`   | `8000`      | Port the dev server listens on                      |
| `PYTHON_BIN` | `python3`   | Interpreter used to create the virtualenv           |
| `VENV_DIR`   | `.venv`     | Virtualenv location                                 |
| `SKIP_DB`    | `0`         | Set to `1` to skip Docker and use your own database |

```bash
# Example: run on another port, with your own PostgreSQL
API_PORT=9000 SKIP_DB=1 ./run.sh
```

To wipe the local database completely: `docker compose down -v`.

## API Reference

**Base URL:** `http://localhost:8000/api/v1`

### Response envelope

Every response, success or failure, has the same shape:

```json
{
  "success": true,
  "message": "Tasks retrived",
  "data": [],
  "errors": null
}
```

On failure, `success` is `false`, `data` is `null`, and `errors` holds field-level details when available:

```json
{
  "success": false,
  "message": "Validation failed",
  "data": null,
  "errors": { "title": ["Title must be at least 2 characters."] }
}
```

### Auth endpoints

Auth is cookie-based: successful `register`, `login` and `refresh` calls set `access_token` and `refresh_token` as HttpOnly cookies. Send requests with credentials included (`credentials: "include"` in `fetch`).

| Method | Endpoint         | Auth   | Body                             | Description                                   |
| ------ | ---------------- | ------ | -------------------------------- | --------------------------------------------- |
| POST   | `/auth/register` | None   | `{ username, email?, password }` | Create an account and sign in (`201`)         |
| POST   | `/auth/login`    | None   | `{ username, password }`         | Sign in; `401` on bad credentials             |
| POST   | `/auth/refresh`  | Cookie | —                                | Renew tokens using the `refresh_token` cookie |
| POST   | `/auth/logout`   | None   | —                                | Blacklist the refresh token and clear cookies |
| GET    | `/auth/me`       | Cookie | —                                | Current user: `{ id, username }`              |

Passwords are checked against Django's validators (minimum length, common and numeric-only passwords, similarity to the username).

### Task endpoints

All task endpoints require authentication and only ever touch the current user's tasks.

| Method | Endpoint        | Description                         |
| ------ | --------------- | ----------------------------------- |
| GET    | `/tasks`        | List tasks (supports filters below) |
| POST   | `/tasks`        | Create a task (`201`)               |
| GET    | `/tasks/<uuid>` | Retrieve one task                   |
| PATCH  | `/tasks/<uuid>` | Partially update a task             |
| DELETE | `/tasks/<uuid>` | Delete a task                       |

**Task object**

```json
{
  "id": "0b6f4c1e-6a3e-4c53-9f4c-2f8f1b7d9a10",
  "title": "Design review",
  "description": "Walk through the new dashboard",
  "priority": "high",
  "category": "work",
  "status": "pending",
  "startDate": "2026-12-11T09:00:00+06:00",
  "endDate": "2026-12-11T10:00:00+06:00"
}
```

| Field         | Type     | Notes                                     |
| ------------- | -------- | ----------------------------------------- |
| `title`       | string   | Required, at least 2 characters, max 255  |
| `description` | string   | Optional, max 1000 characters             |
| `priority`    | enum     | `high` (default), `medium`, `low`         |
| `category`    | enum     | `personal` (default), `work`, `hobby`     |
| `status`      | enum     | `pending` (default), `completed`          |
| `startDate`   | datetime | Required, ISO 8601                        |
| `endDate`     | datetime | Required, must be on or after `startDate` |

**List query parameters** (all optional)

| Parameter    | Values                       | Description                                          |
| ------------ | ---------------------------- | ---------------------------------------------------- |
| `status`     | `pending`, `completed`       | Filter by status                                     |
| `priority`   | `high`, `medium`, `low`      | Filter by priority                                   |
| `category`   | `personal`, `work`, `hobby`  | Filter by category                                   |
| `search`     | text                         | Case-insensitive match on the title                  |
| `start_date` | `YYYY-MM-DD`                 | Tasks ending on or after this date                   |
| `end_date`   | `YYYY-MM-DD`                 | Tasks starting on or before this date                |
| `sort_by`    | `latest` (default), `oldest` | Order by creation time                               |
| `today`      | `true` / `false`             | Tasks that overlap today (in the server's time zone) |
| `missed`     | `true` / `false`             | Pending tasks whose end date has passed              |

`today` and `missed` cannot be combined, and `start_date` must not be after `end_date`.

**Example**

```bash
# Log in and store the cookies
curl -c cookies.txt -H "Content-Type: application/json" \
  -d '{"username":"ada","password":"a-strong-passphrase"}' \
  http://localhost:8000/api/v1/auth/login

# Create a task
curl -b cookies.txt -H "Content-Type: application/json" \
  -d '{"title":"Write docs","startDate":"2026-12-11T09:00:00+06:00","endDate":"2026-12-11T10:00:00+06:00"}' \
  http://localhost:8000/api/v1/tasks

# List pending work tasks
curl -b cookies.txt "http://localhost:8000/api/v1/tasks?status=pending&category=work"
```

Unknown routes under `/api/` return a JSON `404` in the same envelope.

## Project Structure

```
DOOZY_API/
├── core/                 # Project configuration
│   ├── settings.py       #   Settings (DB, JWT, CORS, DRF)
│   ├── urls.py           #   Root URL routing
│   ├── exceptions.py     #   Custom exception handler and API errors
│   └── responses.py      #   success_response / error_response helpers
├── users/                # Authentication
│   ├── authentication.py #   Reads the JWT from the access_token cookie
│   ├── serializers.py    #   Login and registration validation
│   ├── views.py          #   register, login, refresh, logout, me
│   └── urls.py
├── tasks/                # Task management
│   ├── models.py         #   Task model and enums
│   ├── serializers.py    #   Input validation and output shape
│   ├── services.py       #   Business logic and query filtering
│   ├── views.py          #   HTTP layer
│   ├── urls.py
│   └── migrations/
├── docker-compose.yml    # PostgreSQL (and Redis) containers
├── requirements.txt      # Pinned Python dependencies
├── run.sh                # Setup and run helper
├── .env.example          # Environment template
└── manage.py
```

## How Authentication Works

1. **Login or register**: the server issues an access token (15 minutes) and a refresh token (7 days) and sets both as HttpOnly, `SameSite=Lax` cookies. They are marked `Secure` whenever `DEBUG` is off.
2. **Authenticated requests**: `CookieJWTAuthentication` reads the `access_token` cookie and validates it.
3. **Refresh**: when the access token expires, the client calls `POST /auth/refresh`. Refresh tokens rotate, and the old one is blacklisted.
4. **Logout**: the refresh token is blacklisted and both cookies are cleared.

Because the frontend runs on a different origin during development, the API enables CORS with credentials for `http://localhost:3000`.

## Testing

```bash
./run.sh test
```

The test files exist but do not contain tests yet, so contributions here are especially welcome. Django creates and destroys a temporary `test_*` database, which the bundled PostgreSQL user is allowed to do.

## Production Checklist

The defaults are tuned for local development. Before deploying, address the following in `core/settings.py`, your environment and your infrastructure:

- [ ] **Move `SECRET_KEY` out of source control** and load it from the environment. The current key is committed, so treat it as compromised and generate a new one. It also signs the JWTs.
- [ ] **Set `DEBUG = False`** (this also turns on the `Secure` flag for auth cookies).
- [ ] **Set `ALLOWED_HOSTS`** in your environment to your real domain(s), e.g. `ALLOWED_HOSTS=api.example.com`. Do not use `*` in production.
- [ ] **Update `CORS_ALLOWED_ORIGINS` and `CSRF_TRUSTED_ORIGINS`** to your frontend's origin, over HTTPS.
- [ ] **Use strong database credentials** and do not expose PostgreSQL's port publicly.
- [ ] **Serve with a production server** such as Gunicorn or uvicorn behind a reverse proxy, and configure static files (`collectstatic`).
- [ ] **Review cookie settings** (`SameSite`, domain) if the frontend and API live on different sites.

## Troubleshooting

| Problem                                                      | Fix                                                                                      |
| ------------------------------------------------------------ | ---------------------------------------------------------------------------------------- |
| `connection refused` on port 5432                            | The database is not running. Use `./run.sh`, or `docker compose up -d --wait db`.        |
| `ImproperlyConfigured: Set the DB_NAME environment variable` | `.env` is missing. Run `cp .env.example .env`.                                           |
| `password authentication failed`                             | `.env` changed after the volume was created. Reset with `docker compose down -v`.        |
| `port is already allocated`                                  | Another service uses 5432. Change `DB_PORT` in `.env`.                                   |
| `Python 3.12+ is required`                                   | Install a newer Python, or set `PYTHON_BIN=python3.12`.                                  |
| Browser requests fail with a CORS error                      | Run the frontend on `http://localhost:3000`, or add your origin in `core/settings.py`.   |
| Logged out immediately after login                           | Use `credentials: "include"` on requests and make sure the origins match the CORS lists. |

