"""
Tests for the GitHub Cloud Connector API.

Uses httpx's AsyncClient with FastAPI's ASGI transport so tests execute
without a running server and without making real GitHub calls (all GitHub
responses are mocked via pytest-mock / respx).
"""

import pytest
import respx
import httpx
from httpx import AsyncClient

from app.main import app


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
async def client():
    """Async test client backed by the FastAPI ASGI app."""
    async with AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as ac:
        yield ac


# ---------------------------------------------------------------------------
# Health check
# ---------------------------------------------------------------------------


@pytest.mark.anyio
async def test_root_health_check(client: AsyncClient):
    response = await client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["service"] == "GitHub Cloud Connector"


# ---------------------------------------------------------------------------
# Auth — /auth/me
# ---------------------------------------------------------------------------


@pytest.mark.anyio
@respx.mock
async def test_get_me_success(client: AsyncClient):
    respx.get("https://api.github.com/user").mock(
        return_value=httpx.Response(
            200,
            json={
                "login": "testuser",
                "id": 1,
                "name": "Test User",
                "email": "test@example.com",
                "public_repos": 10,
                "followers": 5,
                "following": 3,
                "html_url": "https://github.com/testuser",
            },
        )
    )
    response = await client.get("/auth/me")
    assert response.status_code == 200
    assert response.json()["login"] == "testuser"


@pytest.mark.anyio
@respx.mock
async def test_get_me_invalid_token(client: AsyncClient):
    respx.get("https://api.github.com/user").mock(
        return_value=httpx.Response(401, json={"message": "Bad credentials"})
    )
    response = await client.get("/auth/me")
    assert response.status_code == 401


# ---------------------------------------------------------------------------
# Repos — /repos
# ---------------------------------------------------------------------------

MOCK_REPO = {
    "id": 42,
    "name": "hello-world",
    "full_name": "testuser/hello-world",
    "description": "A test repo",
    "private": False,
    "html_url": "https://github.com/testuser/hello-world",
    "stargazers_count": 3,
    "forks_count": 1,
    "open_issues_count": 0,
    "language": "Python",
    "updated_at": "2024-01-01T00:00:00Z",
}


@pytest.mark.anyio
@respx.mock
async def test_list_user_repos(client: AsyncClient):
    respx.get("https://api.github.com/users/testuser/repos").mock(
        return_value=httpx.Response(200, json=[MOCK_REPO])
    )
    response = await client.get("/repos?username=testuser")
    assert response.status_code == 200
    repos = response.json()
    assert len(repos) == 1
    assert repos[0]["name"] == "hello-world"


@pytest.mark.anyio
@respx.mock
async def test_list_user_repos_not_found(client: AsyncClient):
    respx.get("https://api.github.com/users/nonexistent/repos").mock(
        return_value=httpx.Response(404, json={"message": "Not Found"})
    )
    response = await client.get("/repos?username=nonexistent")
    assert response.status_code == 404


# ---------------------------------------------------------------------------
# Issues — /issues
# ---------------------------------------------------------------------------

MOCK_ISSUE = {
    "id": 1,
    "number": 7,
    "title": "Bug: something is broken",
    "state": "open",
    "html_url": "https://github.com/testuser/hello-world/issues/7",
    "user": {"login": "testuser"},
    "labels": [{"name": "bug"}],
    "created_at": "2024-01-01T00:00:00Z",
    "updated_at": "2024-01-02T00:00:00Z",
    "body": "Details here",
}


@pytest.mark.anyio
@respx.mock
async def test_list_issues(client: AsyncClient):
    respx.get("https://api.github.com/repos/testuser/hello-world/issues").mock(
        return_value=httpx.Response(200, json=[MOCK_ISSUE])
    )
    response = await client.get("/issues?owner=testuser&repo=hello-world")
    assert response.status_code == 200
    issues = response.json()
    assert issues[0]["number"] == 7
    assert issues[0]["labels"] == ["bug"]


@pytest.mark.anyio
@respx.mock
async def test_create_issue(client: AsyncClient):
    respx.post("https://api.github.com/repos/testuser/hello-world/issues").mock(
        return_value=httpx.Response(201, json=MOCK_ISSUE)
    )
    response = await client.post(
        "/issues",
        json={
            "owner": "testuser",
            "repo": "hello-world",
            "title": "Bug: something is broken",
            "body": "Details here",
        },
    )
    assert response.status_code == 201
    assert response.json()["title"] == "Bug: something is broken"


@pytest.mark.anyio
async def test_create_issue_missing_title(client: AsyncClient):
    """Pydantic validation should reject a request with an empty title."""
    response = await client.post(
        "/issues",
        json={"owner": "testuser", "repo": "hello-world", "title": ""},
    )
    assert response.status_code == 422


# ---------------------------------------------------------------------------
# Commits — /commits
# ---------------------------------------------------------------------------

MOCK_COMMIT = {
    "sha": "abc123",
    "commit": {
        "message": "Initial commit",
        "author": {
            "name": "Test User",
            "email": "test@example.com",
            "date": "2024-01-01T00:00:00Z",
        },
    },
    "html_url": "https://github.com/testuser/hello-world/commit/abc123",
}


@pytest.mark.anyio
@respx.mock
async def test_list_commits(client: AsyncClient):
    respx.get("https://api.github.com/repos/testuser/hello-world/commits").mock(
        return_value=httpx.Response(200, json=[MOCK_COMMIT])
    )
    response = await client.get("/commits?owner=testuser&repo=hello-world")
    assert response.status_code == 200
    commits = response.json()
    assert commits[0]["sha"] == "abc123"
    assert commits[0]["message"] == "Initial commit"
