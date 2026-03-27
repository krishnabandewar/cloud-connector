# GitHub Cloud Connector

> A production-ready REST API connector for GitHub — built with **Python 3.11 + FastAPI**.  
> Supports both **Personal Access Token (PAT)** and **OAuth 2.0** authentication, with full repository, issue, commit, and pull-request management.

---

## Table of Contents

- [Overview](#overview)
- [Architecture](#architecture)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [Setup & Installation](#setup--installation)
- [Authentication](#authentication)
  - [Option 1 — Personal Access Token (PAT)](#option-1--personal-access-token-pat)
  - [Option 2 — OAuth 2.0 (Bonus)](#option-2--oauth-20-bonus)
- [Running the Server](#running-the-server)
- [API Reference](#api-reference)
  - [Health](#health)
  - [Authentication Endpoints](#authentication-endpoints)
  - [OAuth 2.0 Endpoints](#oauth-20-endpoints)
  - [Repositories](#repositories)
  - [Issues](#issues)
  - [Commits](#commits)
  - [Pull Requests](#pull-requests)
- [Error Handling](#error-handling)
- [Running Tests](#running-tests)
- [Environment Variables Reference](#environment-variables-reference)

---

## Overview

The GitHub Cloud Connector exposes a clean, well-documented REST API that wraps the [GitHub REST API v3](https://docs.github.com/en/rest). It is designed as a **cloud connector** — a reusable middleware layer that authenticates with GitHub and provides simple, structured endpoints for downstream consumers.

**Key capabilities:**

| Area | What the connector provides |
|---|---|
| Authentication | PAT (always active) + OAuth 2.0 Authorization Code flow |
| Repositories | List repositories for any user or organisation |
| Issues | List issues (with state filter) and create new issues |
| Commits | List commit history, optionally filtered by branch |
| Pull Requests | Create pull requests (bonus) |

---

## Architecture

```
Client (browser / curl / Postman)
        │
        ▼
┌──────────────────────────────────────┐
│           FastAPI Application        │
│                                      │
│  ┌─────────────┐  ┌───────────────┐  │
│  │  Session    │  │  CORS         │  │
│  │  Middleware │  │  Middleware   │  │
│  └──────┬──────┘  └───────────────┘  │
│         │                            │
│  ┌──────▼──────────────────────────┐ │
│  │       Dependency Injection      │ │
│  │  get_github_client()            │ │
│  │  → OAuth token (session) first  │ │
│  │  → PAT fallback (.env)          │ │
│  └──────┬──────────────────────────┘ │
│         │                            │
│  ┌──────▼──────────────────────────┐ │
│  │         Routers                 │ │
│  │  /auth  /oauth  /repos          │ │
│  │  /issues  /commits  /pull-reqs  │ │
│  └──────┬──────────────────────────┘ │
│         │                            │
│  ┌──────▼──────────────────────────┐ │
│  │       GitHubClient (httpx)      │ │
│  │  Async HTTP • Auth headers      │ │
│  │  Pydantic schema mapping        │ │
│  └─────────────────────────────────┘ │
└──────────────────────────────────────┘
        │
        ▼
  GitHub REST API v3
  api.github.com
```

**Token resolution order** (per request):
1. OAuth 2.0 access token stored in the signed session cookie *(if OAuth login was completed)*
2. Personal Access Token from the `.env` file *(always available as fallback)*

---

## Tech Stack

| Component | Library / Version |
|---|---|
| Language | Python 3.11+ |
| Web Framework | FastAPI 0.115 |
| HTTP Client | httpx 0.28 (async) |
| Data Validation | Pydantic v2 |
| Settings | pydantic-settings |
| Session Signing | itsdangerous 2.2 |
| ASGI Server | Uvicorn |
| Testing | pytest + respx (mocked HTTP) |

---

## Project Structure

```
backend-assignment/
│
├── app/
│   ├── __init__.py
│   ├── main.py             # App factory: middleware, routers, exception handlers
│   ├── config.py           # Settings loaded securely from .env
│   ├── github_client.py    # Async GitHub REST client (token-injected)
│   ├── dependencies.py     # get_github_client() FastAPI dependency
│   ├── schemas.py          # Pydantic request/response models
│   │
│   └── routers/
│       ├── __init__.py
│       ├── auth.py          # GET  /auth/me
│       ├── oauth.py         # GET  /oauth/login|callback|status|logout
│       ├── repos.py         # GET  /repos  |  /repos/org
│       ├── issues.py        # GET  /issues  |  POST /issues
│       ├── commits.py       # GET  /commits
│       └── pull_requests.py # POST /pull-requests
│
├── tests/
│   └── test_api.py         # 9 mocked tests (no real GitHub calls needed)
│
├── .env.example            # Template — copy to .env and fill in your values
├── .gitignore              # Excludes .env and Python artefacts
├── pytest.ini              # pytest asyncio config
├── requirements.txt        # Pinned production dependencies
└── README.md
```

---

## Setup & Installation

### Prerequisites

- Python **3.11** or higher
- `pip` (comes with Python)
- A GitHub account

### Steps

```bash
# 1. Clone the repository
git clone https://github.com/krishnabandewar/cloud-connector.git
cd cloud-connector

# 2. Create and activate a virtual environment
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Create your environment file
copy .env.example .env      # Windows
cp .env.example .env        # macOS / Linux

# 5. Edit .env and add your credentials (see Authentication section below)
```

---

## Authentication

The connector supports two authentication modes that can be used simultaneously.

### Option 1 — Personal Access Token (PAT)

**Always active.** All requests use this token unless an OAuth session is active.

**Steps:**

1. Go to https://github.com/settings/tokens
2. Click **"Generate new token (classic)"**
3. Select scopes:
   - `public_repo` — for public repositories only
   - `repo` — for both public and private repositories
4. Copy the generated token
5. Add it to your `.env` file:

```env
GITHUB_TOKEN=ghp_your_token_here
```

---

### Option 2 — OAuth 2.0 (Bonus)

**Browser-based flow.** Once the user authorises via GitHub, an OAuth access token is stored in an encrypted session cookie and automatically used for all API calls for that session.

**Steps:**

1. Go to https://github.com/settings/applications/new
2. Fill in:
   - **Application name**: `GitHub Cloud Connector` (or any name)
   - **Homepage URL**: `http://localhost:8000`
   - **Authorization callback URL**: `http://localhost:8000/oauth/callback`
3. Click **Register application**, then copy the **Client ID** and generate a **Client Secret**
4. Add them to your `.env`:

```env
GITHUB_CLIENT_ID=your_client_id_here
GITHUB_CLIENT_SECRET=your_client_secret_here
OAUTH_REDIRECT_URI=http://localhost:8000/oauth/callback
SESSION_SECRET_KEY=any-long-random-string-you-choose
```

5. Start the server and visit **http://localhost:8000/oauth/login** in your browser

---

## Running the Server

```bash
# Development (auto-reload on file changes)
uvicorn app.main:app --reload

# Production (multi-worker)
uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4
```

| URL | Purpose |
|---|---|
| http://localhost:8000 | Health check |
| http://localhost:8000/docs | Interactive Swagger UI |
| http://localhost:8000/redoc | ReDoc documentation |
| http://localhost:8000/openapi.json | Raw OpenAPI schema |

---

## API Reference

All responses are JSON. All list endpoints support `per_page` (1–100, default 30) and `page` (default 1) query parameters for pagination.

---

### Health

#### `GET /`

Returns service status. No authentication required.

**Response `200`:**
```json
{
  "status": "ok",
  "service": "GitHub Cloud Connector",
  "version": "1.0.0",
  "docs": "/docs",
  "auth_modes": ["PAT (always active)", "OAuth 2.0 (visit /oauth/login)"]
}
```

---

### Authentication Endpoints

#### `GET /auth/me`

Verifies the active token and returns the authenticated GitHub user's profile.  
Uses OAuth token if active, otherwise uses the PAT.

**Response `200`:**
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

**Error `401`:** Token is invalid or expired.

---

### OAuth 2.0 Endpoints

#### `GET /oauth/login`

Redirects the browser to GitHub's OAuth authorization page. Requires `GITHUB_CLIENT_ID` and `GITHUB_CLIENT_SECRET` to be configured.

- Generates a cryptographically random `state` token (CSRF protection)
- Stores `state` in the session cookie before redirect
- Redirects to `https://github.com/login/oauth/authorize`

**Response:** `302 Redirect` → GitHub authorization page  
**Error `501`:** OAuth credentials not configured in `.env`

---

#### `GET /oauth/callback?code=&state=`

GitHub redirects here after the user approves the app.

- Validates `state` against the session value (CSRF check)
- Exchanges the temporary `code` for a durable GitHub access token
- Stores the access token in a signed session cookie (1-hour TTL)
- Returns an HTML success page with a link back to `/docs`

**Error `400`:** State mismatch (CSRF) or GitHub returned an error code.

---

#### `GET /oauth/status`

Shows the current authentication mode for this browser session.

**Response when OAuth is active (`200`):**
```json
{
  "oauth_authenticated": true,
  "auth_mode": "oauth",
  "scopes": "repo, user",
  "note": "OAuth token will be used for all API calls this session."
}
```

**Response when using PAT (`200`):**
```json
{
  "oauth_authenticated": false,
  "auth_mode": "pat",
  "note": "Using Personal Access Token from .env. Visit /oauth/login to authenticate via OAuth."
}
```

---

#### `GET /oauth/logout`

Clears the OAuth token from the session. API calls will fall back to the PAT.  
> Note: This does **not** revoke the token on GitHub. To fully revoke, visit https://github.com/settings/applications.

**Response `200`:**
```json
{
  "message": "OAuth session cleared.",
  "auth_mode": "pat",
  "note": "API calls will now use the PAT from .env."
}
```

---

### Repositories

#### `GET /repos`

List public repositories for a GitHub user, sorted by most recently updated.

**Query parameters:**

| Parameter | Required | Default | Description |
|---|---|---|---|
| `username` | ✅ | — | GitHub username |
| `per_page` | ❌ | `30` | Results per page (1–100) |
| `page` | ❌ | `1` | Page number |

**Example:**
```bash
curl "http://localhost:8000/repos?username=octocat&per_page=5"
```

**Response `200`:**
```json
[
  {
    "id": 1296269,
    "name": "Hello-World",
    "full_name": "octocat/Hello-World",
    "description": "My first repository on GitHub!",
    "private": false,
    "html_url": "https://github.com/octocat/Hello-World",
    "stargazers_count": 2148,
    "forks_count": 1872,
    "open_issues_count": 0,
    "language": null,
    "updated_at": "2024-01-01T00:00:00Z"
  }
]
```

---

#### `GET /repos/org`

List repositories for a GitHub organisation.

**Query parameters:**

| Parameter | Required | Default | Description |
|---|---|---|---|
| `org` | ✅ | — | GitHub organisation name |
| `per_page` | ❌ | `30` | Results per page (1–100) |
| `page` | ❌ | `1` | Page number |

**Example:**
```bash
curl "http://localhost:8000/repos/org?org=github&per_page=5"
```

---

### Issues

#### `GET /issues`

List issues in a repository. Pull requests are automatically excluded.

**Query parameters:**

| Parameter | Required | Default | Description |
|---|---|---|---|
| `owner` | ✅ | — | Repository owner (user or org) |
| `repo` | ✅ | — | Repository name |
| `state` | ❌ | `open` | Filter: `open` \| `closed` \| `all` |
| `per_page` | ❌ | `30` | Results per page (1–100) |
| `page` | ❌ | `1` | Page number |

**Example:**
```bash
curl "http://localhost:8000/issues?owner=octocat&repo=Hello-World&state=open"
```

**Response `200`:**
```json
[
  {
    "id": 1,
    "number": 42,
    "title": "Found a bug in the login flow",
    "state": "open",
    "html_url": "https://github.com/octocat/Hello-World/issues/42",
    "user_login": "octocat",
    "labels": ["bug", "help wanted"],
    "created_at": "2024-01-01T10:00:00Z",
    "updated_at": "2024-01-02T10:00:00Z",
    "body": "Steps to reproduce..."
  }
]
```

---

#### `POST /issues`

Create a new issue in a repository.  
Requires the `repo` scope (or `public_repo` for public repos).

**Request body:**
```json
{
  "owner": "your-username",
  "repo": "your-repo",
  "title": "Found a bug",
  "body": "Steps to reproduce the issue...",
  "labels": ["bug"],
  "assignees": ["collaborator-username"]
}
```

| Field | Required | Description |
|---|---|---|
| `owner` | ✅ | Repository owner |
| `repo` | ✅ | Repository name |
| `title` | ✅ | Issue title (min 1 character) |
| `body` | ❌ | Issue description (Markdown supported) |
| `labels` | ❌ | List of label names |
| `assignees` | ❌ | List of GitHub usernames to assign |

**Example:**
```bash
curl -X POST http://localhost:8000/issues \
  -H "Content-Type: application/json" \
  -d '{
    "owner": "your-username",
    "repo": "your-repo",
    "title": "Found a bug",
    "body": "Describe the bug here"
  }'
```

**Response `201 Created`:** Returns the created issue object (same shape as list items above).

---

### Commits

#### `GET /commits`

List commits from a repository, most recent first.

**Query parameters:**

| Parameter | Required | Default | Description |
|---|---|---|---|
| `owner` | ✅ | — | Repository owner |
| `repo` | ✅ | — | Repository name |
| `branch` | ❌ | default branch | Branch name, tag, or full SHA |
| `per_page` | ❌ | `30` | Results per page (1–100) |
| `page` | ❌ | `1` | Page number |

**Example:**
```bash
curl "http://localhost:8000/commits?owner=octocat&repo=Hello-World&branch=main"
```

**Response `200`:**
```json
[
  {
    "sha": "7fd1a60b01f91b314f59955a4e4d4e80d8edf11d",
    "message": "Merge pull request #6 from Spaceghost/patch-1",
    "author_name": "The Octocat",
    "author_email": "octocat@github.com",
    "authored_at": "2012-03-06T23:06:50Z",
    "html_url": "https://github.com/octocat/Hello-World/commit/7fd1a60"
  }
]
```

---

### Pull Requests

#### `POST /pull-requests` *(Bonus)*

Open a new pull request. Requires the `repo` scope.

**Request body:**
```json
{
  "owner": "your-username",
  "repo": "your-repo",
  "title": "Add new feature",
  "head": "feature-branch",
  "base": "main",
  "body": "## Summary\nDescription of changes made.",
  "draft": false
}
```

| Field | Required | Description |
|---|---|---|
| `owner` | ✅ | Repository owner |
| `repo` | ✅ | Repository name |
| `title` | ✅ | PR title |
| `head` | ✅ | Branch containing your changes |
| `base` | ✅ | Branch to merge into (e.g. `main`) |
| `body` | ❌ | PR description (Markdown supported) |
| `draft` | ❌ | Open as a draft PR (default: `false`) |

**Example:**
```bash
curl -X POST http://localhost:8000/pull-requests \
  -H "Content-Type: application/json" \
  -d '{
    "owner": "your-username",
    "repo": "your-repo",
    "title": "Add new feature",
    "head": "feature-branch",
    "base": "main"
  }'
```

**Response `201 Created`:**
```json
{
  "id": 1,
  "number": 1,
  "title": "Add new feature",
  "state": "open",
  "html_url": "https://github.com/your-username/your-repo/pull/1",
  "head_ref": "feature-branch",
  "base_ref": "main",
  "draft": false,
  "created_at": "2024-01-01T10:00:00Z"
}
```

---

## Error Handling

All errors are returned as structured JSON:

```json
{ "detail": "Human-readable description of the error" }
```

| HTTP Status | When it occurs |
|---|---|
| `400` | Invalid OAuth state (CSRF) or GitHub returned an OAuth error |
| `401` | GitHub token is invalid or expired |
| `403` | Token lacks the required scope for this action |
| `404` | User, organisation, repository, or branch not found |
| `409` | Repository is empty (no commits to list) |
| `422` | Request validation failed (e.g. empty title, non-existent branch for PRs) |
| `501` | OAuth endpoint called without OAuth credentials configured |
| `503` | Could not reach GitHub API (network/DNS failure) |

---

## Running Tests

The test suite uses **respx** to mock all GitHub API responses — no real token or network access is required.

```bash
# Install test dependencies
pip install pytest pytest-anyio respx

# Run all tests with verbose output
pytest tests/ -v
```

**Expected output:**
```
tests/test_api.py::test_root_health_check          PASSED
tests/test_api.py::test_get_me_success             PASSED
tests/test_api.py::test_get_me_invalid_token       PASSED
tests/test_api.py::test_list_user_repos            PASSED
tests/test_api.py::test_list_user_repos_not_found  PASSED
tests/test_api.py::test_list_issues                PASSED
tests/test_api.py::test_create_issue               PASSED
tests/test_api.py::test_create_issue_missing_title PASSED
tests/test_api.py::test_list_commits               PASSED

9 passed in ~1.5s
```

---

## Environment Variables Reference

| Variable | Required | Default | Description |
|---|---|---|---|
| `GITHUB_TOKEN` | ✅ | — | GitHub Personal Access Token |
| `GITHUB_API_BASE_URL` | ❌ | `https://api.github.com` | Override for GitHub Enterprise |
| `GITHUB_CLIENT_ID` | ❌ (OAuth only) | — | OAuth App Client ID |
| `GITHUB_CLIENT_SECRET` | ❌ (OAuth only) | — | OAuth App Client Secret |
| `OAUTH_REDIRECT_URI` | ❌ | `http://localhost:8000/oauth/callback` | Must match GitHub OAuth App setting |
| `SESSION_SECRET_KEY` | ❌ | built-in default | Secret for signing session cookies — **change in production** |

> ⚠️ **Security:** Never commit your `.env` file. It is already listed in `.gitignore`.

---

## License

MIT
