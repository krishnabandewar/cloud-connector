"""
Pull requests router (bonus feature).

POST /pull-requests    → open a new pull request
"""

from fastapi import APIRouter, Depends, HTTPException, status
import httpx

from app.dependencies import get_github_client
from app.github_client import GitHubClient
from app.schemas import CreatePRRequest, PRSummary

router = APIRouter(prefix="/pull-requests", tags=["Pull Requests"])


@router.post(
    "",
    response_model=PRSummary,
    status_code=status.HTTP_201_CREATED,
    summary="Create a pull request (bonus)",
)
async def create_pull_request(
    body: CreatePRRequest,
    client: GitHubClient = Depends(get_github_client),
) -> PRSummary:
    """
    Opens a pull request from `head` into `base` in the specified repository.

    Requires the GitHub token to have the `repo` scope.

    Common error scenarios:
    - 422: head branch doesn't exist, or head is already up-to-date with base.
    - 404: repository not found.
    """
    try:
        data = await client.create_pull_request(
            owner=body.owner,
            repo=body.repo,
            title=body.title,
            head=body.head,
            base=body.base,
            body=body.body,
            draft=body.draft,
        )
        return PRSummary.from_github(data)
    except httpx.HTTPStatusError as exc:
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
                detail=f"GitHub rejected the PR: {exc.response.text}",
            )
        raise HTTPException(status_code=code, detail=f"GitHub API error: {exc.response.text}")
