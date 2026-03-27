"""
Commits router.

GET /commits?owner=&repo=&branch=   → list commits from a repository
"""

from fastapi import APIRouter, Depends, HTTPException, Query, status
import httpx

from app.dependencies import get_github_client
from app.github_client import GitHubClient
from app.schemas import CommitSummary

router = APIRouter(prefix="/commits", tags=["Commits"])


@router.get(
    "",
    response_model=list[CommitSummary],
    summary="List commits in a repository",
)
async def list_commits(
    owner: str = Query(..., description="Repository owner (user or org)"),
    repo: str = Query(..., description="Repository name"),
    branch: str | None = Query(None, description="Branch / ref / SHA. Defaults to the repo's default branch."),
    per_page: int = Query(30, ge=1, le=100, description="Results per page"),
    page: int = Query(1, ge=1, description="Page number"),
    client: GitHubClient = Depends(get_github_client),
) -> list[CommitSummary]:
    """
    Returns a paginated list of commits from the specified repository.

    Optionally filter by `branch` (can also be a full SHA or tag ref).
    """
    try:
        data = await client.list_commits(
            owner,
            repo,
            branch=branch,
            per_page=per_page,
            page=page,
        )
        return [CommitSummary.from_github(c) for c in data]
    except httpx.HTTPStatusError as exc:
        code = exc.response.status_code
        if code == 404:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Repository or branch not found.")
        if code == 401:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="GitHub token is invalid or expired.")
        if code == 409:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Repository is empty — no commits exist yet.",
            )
        raise HTTPException(status_code=code, detail=f"GitHub API error: {exc.response.text}")
