"""
FastAPI dependencies — reusable building blocks injected into route handlers.

The key dependency here is `get_github_client`, which resolves which GitHub
token to use for the current request:

  1. OAuth session token  — set after a successful /oauth/callback flow
  2. PAT fallback         — always available from the .env file

This means every endpoint automatically benefits from OAuth without any
endpoint-level changes; they just depend on `get_github_client`.
"""

from fastapi import Request

from app.config import settings
from app.github_client import GitHubClient


def get_github_client(request: Request) -> GitHubClient:
    """
    Resolve the GitHub token for this request and return a configured client.

    Priority:
      1. OAuth access token stored in the signed session cookie (set after
         a successful /oauth/callback round-trip).
      2. Personal Access Token (PAT) from the .env file (always available).
    """
    oauth_token: str | None = request.session.get("github_oauth_token")
    token = oauth_token or settings.github_token
    return GitHubClient(token=token, base_url=settings.github_api_base_url)
