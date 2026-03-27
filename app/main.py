"""
Application entry point.

Registering routers, global exception handlers, and startup metadata.
"""

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.middleware.sessions import SessionMiddleware
import httpx

from app.config import settings
from app.routers import auth, commits, issues, oauth, pull_requests, repos

# ---------------------------------------------------------------------------
# FastAPI app instance
# ---------------------------------------------------------------------------

app = FastAPI(
    title="GitHub Cloud Connector",
    description=(
        "A clean REST API that bridges your services to GitHub. "
        "Supports **PAT** and **OAuth 2.0** authentication, repository listing, "
        "issue management, commit history, and pull request creation."
    ),
    version="1.0.0",
    contact={
        "name": "Backend Assignment",
    },
    license_info={"name": "MIT"},
)

# ---------------------------------------------------------------------------
# Session middleware — required for OAuth 2.0 token storage
# Must be added BEFORE other middleware.
# ---------------------------------------------------------------------------

app.add_middleware(
    SessionMiddleware,
    secret_key=settings.session_secret_key,
    session_cookie="github_connector_session",
    max_age=3600,          # 1-hour session lifetime
    same_site="lax",
    https_only=False,      # Set to True in production behind HTTPS
)

# ---------------------------------------------------------------------------
# CORS — allow all origins for local development
# ---------------------------------------------------------------------------

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# Global exception handlers
# ---------------------------------------------------------------------------


@app.exception_handler(httpx.HTTPStatusError)
async def github_http_error_handler(request: Request, exc: httpx.HTTPStatusError) -> JSONResponse:
    """Catch any unhandled GitHub HTTP errors and return a clean response."""
    return JSONResponse(
        status_code=exc.response.status_code,
        content={"detail": f"GitHub API returned {exc.response.status_code}: {exc.response.text}"},
    )


@app.exception_handler(httpx.RequestError)
async def github_request_error_handler(request: Request, exc: httpx.RequestError) -> JSONResponse:
    """Handle network-level errors (timeouts, DNS failures, etc.)."""
    return JSONResponse(
        status_code=503,
        content={"detail": f"Could not reach GitHub API: {exc!s}"},
    )


# ---------------------------------------------------------------------------
# Routers
# ---------------------------------------------------------------------------

app.include_router(auth.router)
app.include_router(oauth.router)
app.include_router(repos.router)
app.include_router(issues.router)
app.include_router(commits.router)
app.include_router(pull_requests.router)

# ---------------------------------------------------------------------------
# Health / root
# ---------------------------------------------------------------------------


@app.get("/", tags=["Health"], summary="Health check")
async def root() -> dict:
    """Returns a simple health-check payload to confirm the service is running."""
    return {
        "status": "ok",
        "service": "GitHub Cloud Connector",
        "version": "1.0.0",
        "docs": "/docs",
        "auth_modes": ["PAT (always active)", "OAuth 2.0 (visit /oauth/login)"],
    }
