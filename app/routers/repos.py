"""
Repositories router.

GET /repos?username=<login>         → list repos for a GitHub user
GET /repos/org?org=<org_name>       → list repos for a GitHub organisation
"""

from fastapi import APIRouter, Depends, HTTPException, Query, status
import httpx

from app.dependencies import get_github_client
from app.github_client import GitHubClient
from app.schemas import RepoSummary

router = APIRouter(prefix="/repos", tags=["Repositories"])


def _handle_http_error(exc: httpx.HTTPStatusError) -> None:
    """Translate GitHub HTTP errors into meaningful FastAPI responses."""
    code = exc.response.status_code
    if code == 404:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User or organisation not found on GitHub.")
    if code == 401:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="GitHub token is invalid or expired.")
    if code == 403:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access forbidden — check token scopes.")
    raise HTTPException(status_code=code, detail=f"GitHub API error: {exc.response.text}")


@router.get(
    "",
    response_model=list[RepoSummary],
    summary="List repositories for a GitHub user",
)
async def list_user_repos(
    username: str = Query(..., description="GitHub username"),
    per_page: int = Query(30, ge=1, le=100, description="Results per page (max 100)"),
    page: int = Query(1, ge=1, description="Page number"),
    client: GitHubClient = Depends(get_github_client),
) -> list[RepoSummary]:
    """
    Returns a paginated list of public repositories for the specified
    GitHub user, sorted by most recently updated.
    """
    try:
        data = await client.list_user_repos(username, per_page=per_page, page=page)
        return [RepoSummary.from_github(r) for r in data]
    except httpx.HTTPStatusError as exc:
        _handle_http_error(exc)
    return []  # unreachable — satisfies mypy


@router.get(
    "/org",
    response_model=list[RepoSummary],
    summary="List repositories for a GitHub organisation",
)
async def list_org_repos(
    org: str = Query(..., description="GitHub organisation name"),
    per_page: int = Query(30, ge=1, le=100, description="Results per page (max 100)"),
    page: int = Query(1, ge=1, description="Page number"),
    client: GitHubClient = Depends(get_github_client),
) -> list[RepoSummary]:
    """
    Returns a paginated list of repositories for the specified
    GitHub organisation, sorted by most recently updated.
    """
    try:
        data = await client.list_org_repos(org, per_page=per_page, page=page)
        return [RepoSummary.from_github(r) for r in data]
    except httpx.HTTPStatusError as exc:
        _handle_http_error(exc)
    return []
