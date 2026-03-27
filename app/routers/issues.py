"""
Issues router.

GET  /issues?owner=&repo=&state=    → list issues in a repository
POST /issues                        → create a new issue
"""

from fastapi import APIRouter, Depends, HTTPException, Query, status
import httpx

from app.dependencies import get_github_client
from app.github_client import GitHubClient
from app.schemas import CreateIssueRequest, IssueSummary

router = APIRouter(prefix="/issues", tags=["Issues"])


def _handle_http_error(exc: httpx.HTTPStatusError) -> None:
    code = exc.response.status_code
    if code == 404:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Repository not found.")
    if code == 401:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="GitHub token is invalid or expired.")
    if code == 403:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access forbidden — check token scopes.")
    if code == 422:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"GitHub rejected the request: {exc.response.text}",
        )
    raise HTTPException(status_code=code, detail=f"GitHub API error: {exc.response.text}")


@router.get(
    "",
    response_model=list[IssueSummary],
    summary="List issues in a repository",
)
async def list_issues(
    owner: str = Query(..., description="Repository owner (user or org)"),
    repo: str = Query(..., description="Repository name"),
    state: str = Query("open", pattern="^(open|closed|all)$", description="Issue state filter"),
    per_page: int = Query(30, ge=1, le=100, description="Results per page"),
    page: int = Query(1, ge=1, description="Page number"),
    client: GitHubClient = Depends(get_github_client),
) -> list[IssueSummary]:
    """
    Returns issues (excluding pull requests) for the given repository.
    Filter by `state`: open | closed | all.
    """
    try:
        data = await client.list_issues(owner, repo, state=state, per_page=per_page, page=page)
        return [IssueSummary.from_github(i) for i in data]
    except httpx.HTTPStatusError as exc:
        _handle_http_error(exc)
    return []


@router.post(
    "",
    response_model=IssueSummary,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new issue in a repository",
)
async def create_issue(
    body: CreateIssueRequest,
    client: GitHubClient = Depends(get_github_client),
) -> IssueSummary:
    """
    Opens a new issue in the specified repository.

    Requires the GitHub token to have the `repo` scope (or `public_repo`
    for public repositories).
    """
    try:
        data = await client.create_issue(
            owner=body.owner,
            repo=body.repo,
            title=body.title,
            body=body.body,
            labels=body.labels or None,
            assignees=body.assignees or None,
        )
        return IssueSummary.from_github(data)
    except httpx.HTTPStatusError as exc:
        _handle_http_error(exc)
    raise HTTPException(status_code=500, detail="Unexpected error")
