# GitHub Cloud Connector

A clean, modular REST API built with **FastAPI** that connects to the GitHub REST API v3. It demonstrates secure authentication, real API integration, and proper error handling — built as a backend assignment.

---

## Features

| Feature | Endpoint | Method |
|---|---|---|
| Verify GitHub token | `/auth/me` | `GET` |
| List user repositories | `/repos?username=` | `GET` |
| List org repositories | `/repos/org?org=` | `GET` |
| List issues | `/issues?owner=&repo=` | `GET` |
| Create an issue | `/issues` | `POST` |
| List commits | `/commits?owner=&repo=` | `GET` |
| Create a pull request *(bonus)* | `/pull-requests` | `POST` |
| Health check | `/` | `GET` |

---

## Tech Stack

- **Language**: Python 3.11+
- **Framework**: [FastAPI](https://fastapi.tiangolo.com/)
- **HTTP Client**: [httpx](https://www.python-httpx.org/) (async)
- **Validation**: [Pydantic v2](https://docs.pydantic.dev/)
- **Server**: [Uvicorn](https://www.uvicorn.org/)

---

## Project Structure

```
backend-assignment/
├── app/
│   ├── __init__.py
│   ├── main.py            # FastAPI app factory, middleware, exception handlers
│   ├── config.py          # Settings loaded securely from .env
│   ├── github_client.py   # Async GitHub HTTP client (auth + API calls)
│   ├── schemas.py         # Pydantic request / response models
│   └── routers/
│       ├── __init__.py
│       ├── auth.py         # GET /auth/me
│       ├── repos.py        # GET /repos, GET /repos/org
│       ├── issues.py       # GET /issues, POST /issues
│       ├── commits.py      # GET /commits
│       └── pull_requests.py # POST /pull-requests
├── tests/
│   └── test_api.py        # pytest tests (mocked via respx)
├── .env.example           # Template — copy to .env and fill in your token
├── .gitignore
├── pytest.ini
├── requirements.txt
└── README.md
```

---

## Setup Instructions

### 1. Prerequisites

- Python **3.11** or higher
- A [GitHub Personal Access Token](https://github.com/settings/tokens)
  - For public repos only: select `public_repo` scope
  - For private repos: select `repo` scope

### 2. Clone / navigate to the project

```bash
cd backend-assignment
```

### 3. Create a virtual environment

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS / Linux
python -m venv venv
source venv/bin/activate
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

### 5. Configure your GitHub token

```bash
# Copy the example env file
copy .env.example .env       # Windows
cp .env.example .env         # macOS / Linux
```

Open `.env` and replace the placeholder with your real token:

```env
GITHUB_TOKEN=ghp_your_real_token_here
```

> ⚠️ **Never commit `.env`** — it is already listed in `.gitignore`.

---

## Running the Server

```bash
uvicorn app.main:app --reload
```

The API will be available at **http://localhost:8000**

- **Interactive docs (Swagger UI)**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

---

## API Endpoints

### `GET /` — Health Check

```bash
curl http://localhost:8000/
```

```json
{ "status": "ok", "service": "GitHub Cloud Connector", "version": "1.0.0" }
```

---

### `GET /auth/me` — Verify Token

Confirms your PAT is valid and returns your GitHub profile.

```bash
curl http://localhost:8000/auth/me
```

```json
{
  "login": "octocat",
  "id": 1,
  "name": "The Octocat",
  "email": null,
  "public_repos": 8,
  "followers": 9000,
  "following": 9,
  "html_url": "https://github.com/octocat"
}
```

---

### `GET /repos` — List User Repositories

```bash
curl "http://localhost:8000/repos?username=octocat&per_page=5"
```

**Query parameters:**

| Param | Required | Default | Description |
|---|---|---|---|
| `username` | ✅ | — | GitHub username |
| `per_page` | ❌ | 30 | Results per page (1–100) |
| `page` | ❌ | 1 | Page number |

---

### `GET /repos/org` — List Organisation Repositories

```bash
curl "http://localhost:8000/repos/org?org=github"
```

---

### `GET /issues` — List Issues

```bash
curl "http://localhost:8000/issues?owner=octocat&repo=Hello-World&state=open"
```

**Query parameters:**

| Param | Required | Default | Description |
|---|---|---|---|
| `owner` | ✅ | — | Repo owner |
| `repo` | ✅ | — | Repo name |
| `state` | ❌ | `open` | `open` / `closed` / `all` |
| `per_page` | ❌ | 30 | Results per page |
| `page` | ❌ | 1 | Page number |

---

### `POST /issues` — Create an Issue

```bash
curl -X POST http://localhost:8000/issues \
  -H "Content-Type: application/json" \
  -d '{
    "owner": "your-username",
    "repo": "your-repo",
    "title": "Found a bug",
    "body": "Steps to reproduce...",
    "labels": ["bug"],
    "assignees": []
  }'
```

Returns `201 Created` with the new issue details.

---

### `GET /commits` — List Commits

```bash
curl "http://localhost:8000/commits?owner=octocat&repo=Hello-World&branch=main"
```

**Query parameters:**

| Param | Required | Default | Description |
|---|---|---|---|
| `owner` | ✅ | — | Repo owner |
| `repo` | ✅ | — | Repo name |
| `branch` | ❌ | default branch | Branch / ref / SHA |
| `per_page` | ❌ | 30 | Results per page |
| `page` | ❌ | 1 | Page number |

---

### `POST /pull-requests` — Create a Pull Request *(bonus)*

```bash
curl -X POST http://localhost:8000/pull-requests \
  -H "Content-Type: application/json" \
  -d '{
    "owner": "your-username",
    "repo": "your-repo",
    "title": "Add new feature",
    "head": "feature-branch",
    "base": "main",
    "body": "Description of changes",
    "draft": false
  }'
```

---

## Running Tests

Install test dependencies:

```bash
pip install pytest pytest-anyio respx
```

Run the test suite:

```bash
pytest tests/ -v
```

All tests use **mocked GitHub responses** (via `respx`) — no real network calls or token needed.

---

## Authentication Details

Authentication uses a **GitHub Personal Access Token (PAT)** passed as a `Bearer` token in the `Authorization` header of every GitHub API request.

The token is loaded exclusively from the `.env` file via `pydantic-settings`. It is **never hardcoded** anywhere in the source code.

### Required Token Scopes

| Use case | Required scope |
|---|---|
| Read public repos & issues | `public_repo` |
| Read/write private repos & issues | `repo` |
| Create pull requests | `repo` |

Generate your token at: https://github.com/settings/tokens

---

## Error Handling

All GitHub API errors are caught and converted to descriptive HTTP responses:

| HTTP Status | Meaning |
|---|---|
| `401` | Invalid or expired token |
| `403` | Token lacks required scope |
| `404` | User / org / repo not found |
| `409` | Repository is empty (no commits) |
| `422` | Invalid input (e.g. branch doesn't exist) |
| `503` | Cannot reach GitHub API (network error) |

---

## License

MIT
