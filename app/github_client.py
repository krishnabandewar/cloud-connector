"""
GitHub HTTP client — a thin wrapper around httpx that injects
authentication headers and handles common HTTP error scenarios.

The client is instantiated with a specific token so it can transparently
use either a Personal Access Token (PAT) or an OAuth 2.0 access token,
depending on which authentication mode is active for the current request.
"""

from typing import Any

import httpx


class GitHubClient:
    """
    Reusable async HTTP client for the GitHub REST API v3.

    Every method raises an httpx.HTTPStatusError on 4xx/5xx responses,
    which is caught by the route-level exception handlers and converted
    into meaningful FastAPI HTTP responses.
    """

    def __init__(self, token: str, base_url: str = "https://api.github.com") -> None:
        self._base_url = base_url
        self._headers = {
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    async def _get(self, path: str, params: dict[str, Any] | None = None) -> Any:
        async with httpx.AsyncClient(base_url=self._base_url, headers=self._headers) as client:
            response = await client.get(path, params=params)
            response.raise_for_status()
            return response.json()

    async def _post(self, path: str, payload: dict[str, Any]) -> Any:
        async with httpx.AsyncClient(base_url=self._base_url, headers=self._headers) as client:
            response = await client.post(path, json=payload)
            response.raise_for_status()
            return response.json()

    # ------------------------------------------------------------------
    # Repositories
    # ------------------------------------------------------------------

    async def list_user_repos(
        self,
        username: str,
        per_page: int = 30,
        page: int = 1,
    ) -> list[dict[str, Any]]:
        """Return public repositories for a given GitHub username."""
        return await self._get(
            f"/users/{username}/repos",
            params={"per_page": per_page, "page": page, "sort": "updated"},
        )

    async def list_org_repos(
        self,
        org: str,
        per_page: int = 30,
        page: int = 1,
    ) -> list[dict[str, Any]]:
        """Return repositories belonging to a GitHub organisation."""
        return await self._get(
            f"/orgs/{org}/repos",
            params={"per_page": per_page, "page": page, "sort": "updated"},
        )

    # ------------------------------------------------------------------
    # Issues
    # ------------------------------------------------------------------

    async def list_issues(
        self,
        owner: str,
        repo: str,
        state: str = "open",
        per_page: int = 30,
        page: int = 1,
    ) -> list[dict[str, Any]]:
        """List issues in owner/repo (excludes pull requests)."""
        raw: list[dict[str, Any]] = await self._get(
            f"/repos/{owner}/{repo}/issues",
            params={"state": state, "per_page": per_page, "page": page},
        )
        # GitHub's /issues endpoint returns PRs too; filter them out
        return [item for item in raw if "pull_request" not in item]

    async def create_issue(
        self,
        owner: str,
        repo: str,
        title: str,
        body: str | None = None,
        labels: list[str] | None = None,
        assignees: list[str] | None = None,
    ) -> dict[str, Any]:
        """Open a new issue in owner/repo."""
        payload: dict[str, Any] = {"title": title}
        if body:
            payload["body"] = body
        if labels:
            payload["labels"] = labels
        if assignees:
            payload["assignees"] = assignees
        return await self._post(f"/repos/{owner}/{repo}/issues", payload)

    # ------------------------------------------------------------------
    # Commits
    # ------------------------------------------------------------------

    async def list_commits(
        self,
        owner: str,
        repo: str,
        branch: str | None = None,
        per_page: int = 30,
        page: int = 1,
    ) -> list[dict[str, Any]]:
        """Return commits from a repository, optionally filtered by branch."""
        params: dict[str, Any] = {"per_page": per_page, "page": page}
        if branch:
            params["sha"] = branch
        return await self._get(f"/repos/{owner}/{repo}/commits", params=params)

    # ------------------------------------------------------------------
    # Pull Requests (bonus)
    # ------------------------------------------------------------------

    async def create_pull_request(
        self,
        owner: str,
        repo: str,
        title: str,
        head: str,
        base: str,
        body: str | None = None,
        draft: bool = False,
    ) -> dict[str, Any]:
        """Open a pull request in owner/repo."""
        payload: dict[str, Any] = {
            "title": title,
            "head": head,
            "base": base,
            "draft": draft,
        }
        if body:
            payload["body"] = body
        return await self._post(f"/repos/{owner}/{repo}/pulls", payload)

    # ------------------------------------------------------------------
    # Auth verification
    # ------------------------------------------------------------------

    async def get_authenticated_user(self) -> dict[str, Any]:
        """Return the GitHub profile of the authenticated user (token check)."""
        return await self._get("/user")

