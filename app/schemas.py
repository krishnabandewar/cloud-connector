"""
Pydantic request / response schemas.

Keeping schemas in a dedicated module separates data-contract concerns
from routing logic and makes the API easy to document/test.
"""

from __future__ import annotations

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Repositories
# ---------------------------------------------------------------------------


class RepoSummary(BaseModel):
    id: int
    name: str
    full_name: str
    description: str | None
    private: bool
    html_url: str
    stargazers_count: int
    forks_count: int
    open_issues_count: int
    language: str | None
    updated_at: str | None

    @classmethod
    def from_github(cls, data: dict) -> "RepoSummary":
        return cls(
            id=data["id"],
            name=data["name"],
            full_name=data["full_name"],
            description=data.get("description"),
            private=data["private"],
            html_url=data["html_url"],
            stargazers_count=data.get("stargazers_count", 0),
            forks_count=data.get("forks_count", 0),
            open_issues_count=data.get("open_issues_count", 0),
            language=data.get("language"),
            updated_at=data.get("updated_at"),
        )


# ---------------------------------------------------------------------------
# Issues
# ---------------------------------------------------------------------------


class IssueSummary(BaseModel):
    id: int
    number: int
    title: str
    state: str
    html_url: str
    user_login: str | None
    labels: list[str]
    created_at: str
    updated_at: str | None
    body: str | None

    @classmethod
    def from_github(cls, data: dict) -> "IssueSummary":
        return cls(
            id=data["id"],
            number=data["number"],
            title=data["title"],
            state=data["state"],
            html_url=data["html_url"],
            user_login=data.get("user", {}).get("login"),
            labels=[lbl["name"] for lbl in data.get("labels", [])],
            created_at=data["created_at"],
            updated_at=data.get("updated_at"),
            body=data.get("body"),
        )


class CreateIssueRequest(BaseModel):
    owner: str = Field(..., description="Repository owner (user or org)")
    repo: str = Field(..., description="Repository name")
    title: str = Field(..., min_length=1, description="Issue title")
    body: str | None = Field(None, description="Issue body (Markdown supported)")
    labels: list[str] = Field(default_factory=list, description="Label names to add")
    assignees: list[str] = Field(default_factory=list, description="GitHub usernames to assign")


# ---------------------------------------------------------------------------
# Commits
# ---------------------------------------------------------------------------


class CommitSummary(BaseModel):
    sha: str
    message: str
    author_name: str | None
    author_email: str | None
    authored_at: str | None
    html_url: str

    @classmethod
    def from_github(cls, data: dict) -> "CommitSummary":
        commit = data.get("commit", {})
        author = commit.get("author", {})
        return cls(
            sha=data["sha"],
            message=commit.get("message", ""),
            author_name=author.get("name"),
            author_email=author.get("email"),
            authored_at=author.get("date"),
            html_url=data.get("html_url", ""),
        )


# ---------------------------------------------------------------------------
# Pull Requests (bonus)
# ---------------------------------------------------------------------------


class CreatePRRequest(BaseModel):
    owner: str = Field(..., description="Repository owner")
    repo: str = Field(..., description="Repository name")
    title: str = Field(..., min_length=1, description="PR title")
    head: str = Field(..., description="Branch that contains the changes")
    base: str = Field(..., description="Branch to merge into (e.g. main)")
    body: str | None = Field(None, description="PR description (Markdown supported)")
    draft: bool = Field(False, description="Open as draft PR")


class PRSummary(BaseModel):
    id: int
    number: int
    title: str
    state: str
    html_url: str
    head_ref: str
    base_ref: str
    draft: bool
    created_at: str

    @classmethod
    def from_github(cls, data: dict) -> "PRSummary":
        return cls(
            id=data["id"],
            number=data["number"],
            title=data["title"],
            state=data["state"],
            html_url=data["html_url"],
            head_ref=data["head"]["ref"],
            base_ref=data["base"]["ref"],
            draft=data.get("draft", False),
            created_at=data["created_at"],
        )


# ---------------------------------------------------------------------------
# Auth / Me
# ---------------------------------------------------------------------------


class AuthenticatedUser(BaseModel):
    login: str
    id: int
    name: str | None
    email: str | None
    public_repos: int
    followers: int
    following: int
    html_url: str

    @classmethod
    def from_github(cls, data: dict) -> "AuthenticatedUser":
        return cls(
            login=data["login"],
            id=data["id"],
            name=data.get("name"),
            email=data.get("email"),
            public_repos=data.get("public_repos", 0),
            followers=data.get("followers", 0),
            following=data.get("following", 0),
            html_url=data["html_url"],
        )


# ---------------------------------------------------------------------------
# Generic error shape
# ---------------------------------------------------------------------------


class ErrorResponse(BaseModel):
    detail: str
