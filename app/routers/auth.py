"""
Auth router — exposes a simple token-verification endpoint.

GET /auth/me → returns the GitHub profile associated with the active token
               (OAuth session token if logged in, otherwise PAT).
"""

from fastapi import APIRouter, Depends, HTTPException, status
import httpx

from app.dependencies import get_github_client
from app.github_client import GitHubClient
from app.schemas import AuthenticatedUser

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.get(
    "/me",
    response_model=AuthenticatedUser,
    summary="Verify token & return authenticated user",
    responses={401: {"description": "Invalid or expired GitHub token"}},
)
async def get_me(client: GitHubClient = Depends(get_github_client)) -> AuthenticatedUser:
    """
    Validates the active token (OAuth or PAT) by fetching the authenticated
    user's profile from GitHub.

    Use this endpoint to confirm the connector is properly configured
    before calling other endpoints.
    """
    try:
        data = await client.get_authenticated_user()
        return AuthenticatedUser.from_github(data)
    except httpx.HTTPStatusError as exc:
        if exc.response.status_code == 401:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="GitHub token is invalid or has expired. Check your GITHUB_TOKEN in .env.",
            )
        raise HTTPException(
            status_code=exc.response.status_code,
            detail=f"GitHub API error: {exc.response.text}",
        )
