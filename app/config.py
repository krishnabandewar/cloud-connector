"""
Application configuration loaded from environment variables.
All secrets are read from a .env file — never hardcoded.
"""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central settings object populated from the .env file."""

    # ------------------------------------------------------------------
    # PAT authentication (required — used as fallback when OAuth is not active)
    # ------------------------------------------------------------------
    github_token: str

    # Optional: GitHub API base URL (useful for GitHub Enterprise)
    github_api_base_url: str = "https://api.github.com"

    # ------------------------------------------------------------------
    # OAuth 2.0 settings (optional — only needed for the OAuth flow)
    # Register an OAuth App at https://github.com/settings/applications/new
    # ------------------------------------------------------------------
    github_client_id: str | None = None
    github_client_secret: str | None = None

    # The callback URL registered in your GitHub OAuth App
    oauth_redirect_uri: str = "http://localhost:8000/oauth/callback"

    # Secret key for signing the session cookie — change in production!
    session_secret_key: str = "change-me-in-production-use-a-long-random-string-32chars"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")


# Singleton instance reused across the app
settings = Settings()  # type: ignore[call-arg]
