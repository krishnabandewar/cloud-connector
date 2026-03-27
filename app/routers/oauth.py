"""
OAuth 2.0 router — implements the GitHub Authorization Code flow.

Endpoints:
  GET  /oauth/login    → Redirects the user to GitHub to authorise the app
  GET  /oauth/callback → GitHub calls this back with a code; exchanges it
                         for an access token and stores it in the session
  GET  /oauth/status   → Shows current auth mode (oauth vs pat)
  GET  /oauth/logout   → Clears the OAuth session token

How the token flows to existing endpoints:
  After a successful /oauth/callback, the OAuth access token is persisted
  in a signed, server-side session cookie.  The `get_github_client`
  dependency (app/dependencies.py) reads that cookie first; if present it
  builds a GitHubClient with the OAuth token, otherwise it falls back to
  the PAT from .env.  This means /repos, /issues, /commits, etc. all
  automatically use the right token without any endpoint-level changes.
"""

import secrets
from urllib.parse import urlencode

import httpx
from fastapi import APIRouter, HTTPException, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse

from app.config import settings
from app.dependencies import get_github_client
from app.schemas import AuthenticatedUser

router = APIRouter(prefix="/oauth", tags=["OAuth 2.0"])

# GitHub OAuth endpoints
_GITHUB_AUTHORIZE_URL = "https://github.com/login/oauth/authorize"
_GITHUB_TOKEN_URL = "https://github.com/login/oauth/access_token"

# Scopes requested from the user — covers repos and user profile
_SCOPES = "repo user"


def _require_oauth_config() -> None:
    """Raise 501 if the OAuth credentials are not configured in .env."""
    if not settings.github_client_id or not settings.github_client_secret:
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail=(
                "OAuth 2.0 is not configured. "
                "Add GITHUB_CLIENT_ID and GITHUB_CLIENT_SECRET to your .env file, "
                "then register http://localhost:8000/oauth/callback as the callback URL "
                "in your GitHub OAuth App settings."
            ),
        )


# ---------------------------------------------------------------------------
# GET /oauth/login
# ---------------------------------------------------------------------------


@router.get(
    "/login",
    summary="Start GitHub OAuth 2.0 login flow",
    response_class=RedirectResponse,
    responses={
        302: {"description": "Redirect to GitHub authorisation page"},
        501: {"description": "OAuth credentials not configured"},
    },
)
async def oauth_login(request: Request) -> RedirectResponse:
    """
    Initiates the OAuth 2.0 Authorization Code flow.

    Generates a cryptographically random `state` token (CSRF protection),
    stores it in the session, then redirects the user's browser to GitHub's
    authorisation page.  GitHub will redirect back to `/oauth/callback`
    once the user approves (or denies) the request.

    **Before using this endpoint you must:**
    1. Create a GitHub OAuth App at https://github.com/settings/applications/new
    2. Set the callback URL to `http://localhost:8000/oauth/callback`
    3. Copy the Client ID and Client Secret into your `.env` file
    """
    _require_oauth_config()

    # Generate a random state value for CSRF protection
    state = secrets.token_urlsafe(32)
    request.session["oauth_state"] = state

    params = urlencode({
        "client_id": settings.github_client_id,
        "redirect_uri": settings.oauth_redirect_uri,
        "scope": _SCOPES,
        "state": state,
    })

    return RedirectResponse(url=f"{_GITHUB_AUTHORIZE_URL}?{params}")


# ---------------------------------------------------------------------------
# GET /oauth/callback
# ---------------------------------------------------------------------------

_SUCCESS_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <title>GitHub OAuth — Success</title>
  <style>
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{
      font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
      background: linear-gradient(135deg, #0f0c29, #302b63, #24243e);
      min-height: 100vh;
      display: flex;
      align-items: center;
      justify-content: center;
      color: #fff;
    }}
    .card {{
      background: rgba(255,255,255,0.07);
      backdrop-filter: blur(12px);
      border: 1px solid rgba(255,255,255,0.15);
      border-radius: 16px;
      padding: 48px 56px;
      max-width: 480px;
      text-align: center;
      box-shadow: 0 20px 60px rgba(0,0,0,0.4);
    }}
    .icon {{ font-size: 56px; margin-bottom: 20px; }}
    h1 {{ font-size: 1.8rem; margin-bottom: 10px; color: #7ee787; }}
    p {{ color: rgba(255,255,255,0.7); margin-bottom: 8px; line-height: 1.6; }}
    .user {{ font-weight: 700; color: #fff; font-size: 1.1rem; }}
    .badge {{
      display: inline-block;
      background: rgba(126,231,135,0.15);
      border: 1px solid #7ee787;
      color: #7ee787;
      border-radius: 20px;
      padding: 4px 14px;
      font-size: 0.78rem;
      margin: 16px 0;
      letter-spacing: 0.05em;
    }}
    a {{
      display: inline-block;
      margin-top: 24px;
      padding: 12px 28px;
      background: linear-gradient(90deg, #238636, #2ea043);
      color: #fff;
      text-decoration: none;
      border-radius: 8px;
      font-weight: 600;
      transition: opacity 0.2s;
    }}
    a:hover {{ opacity: 0.85; }}
  </style>
</head>
<body>
  <div class="card">
    <div class="icon">✅</div>
    <h1>OAuth Connected!</h1>
    <p>Authenticated as</p>
    <p class="user">@{login}</p>
    <span class="badge">OAuth 2.0 • Active Session</span>
    <p>All API endpoints will now use your OAuth token.<br>
       It is stored in an encrypted session cookie.</p>
    <a href="/docs">Open API Docs →</a>
  </div>
</body>
</html>
"""


@router.get(
    "/callback",
    summary="GitHub OAuth 2.0 callback — exchanges code for token",
    response_class=HTMLResponse,
    responses={
        200: {"description": "OAuth success page"},
        400: {"description": "Invalid state or GitHub returned an error"},
    },
)
async def oauth_callback(code: str, state: str, request: Request) -> HTMLResponse:
    """
    GitHub redirects here after the user authorises the app.

    Validates the CSRF `state`, exchanges the temporary `code` for a
    durable access token, stores it in the signed session cookie, and
    renders a success page.  From this point on every API call uses the
    OAuth token automatically.
    """
    _require_oauth_config()

    # --- CSRF check --------------------------------------------------------
    stored_state = request.session.pop("oauth_state", None)
    if not stored_state or stored_state != state:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid OAuth state parameter — possible CSRF attack. Please restart the login flow.",
        )

    # --- Exchange authorisation code for an access token ------------------
    async with httpx.AsyncClient() as http:
        token_response = await http.post(
            _GITHUB_TOKEN_URL,
            headers={"Accept": "application/json"},
            data={
                "client_id": settings.github_client_id,
                "client_secret": settings.github_client_secret,
                "code": code,
                "redirect_uri": settings.oauth_redirect_uri,
            },
        )
        token_response.raise_for_status()
        token_data: dict = token_response.json()

    if "error" in token_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"GitHub OAuth error: {token_data.get('error_description', token_data['error'])}",
        )

    access_token: str = token_data["access_token"]

    # --- Store token in session -------------------------------------------
    request.session["github_oauth_token"] = access_token

    # --- Fetch user profile to display on success page --------------------
    client = get_github_client(request)
    try:
        user_data = await client.get_authenticated_user()
        login = user_data.get("login", "unknown")
    except Exception:
        login = "unknown"

    return HTMLResponse(content=_SUCCESS_HTML.format(login=login))


# ---------------------------------------------------------------------------
# GET /oauth/status
# ---------------------------------------------------------------------------


@router.get(
    "/status",
    summary="Check current authentication mode",
)
async def oauth_status(request: Request) -> dict:
    """
    Returns the current authentication mode for this session.

    - `oauth_authenticated`: true if an OAuth session token is active
    - `auth_mode`: `"oauth"` or `"pat"`
    - `scopes`: OAuth scopes granted (only present in oauth mode)
    """
    oauth_token: str | None = request.session.get("github_oauth_token")

    if oauth_token:
        # Fetch the scopes from GitHub to show them
        try:
            async with httpx.AsyncClient() as http:
                head_resp = await http.head(
                    "https://api.github.com/user",
                    headers={"Authorization": f"Bearer {oauth_token}"},
                )
                scopes = head_resp.headers.get("x-oauth-scopes", "unknown")
        except Exception:
            scopes = "unknown"

        return {
            "oauth_authenticated": True,
            "auth_mode": "oauth",
            "scopes": scopes,
            "note": "OAuth token will be used for all API calls this session.",
        }

    return {
        "oauth_authenticated": False,
        "auth_mode": "pat",
        "note": "Using Personal Access Token from .env. Visit /oauth/login to authenticate via OAuth.",
    }


# ---------------------------------------------------------------------------
# GET /oauth/logout
# ---------------------------------------------------------------------------


@router.get(
    "/logout",
    summary="Clear OAuth session token",
)
async def oauth_logout(request: Request) -> dict:
    """
    Clears the OAuth access token from the session cookie.

    After logout, API calls fall back to the PAT from `.env`.
    The OAuth token is NOT revoked on GitHub — to fully revoke it,
    visit https://github.com/settings/applications.
    """
    had_token = "github_oauth_token" in request.session
    request.session.pop("github_oauth_token", None)

    return {
        "message": "OAuth session cleared." if had_token else "No OAuth session was active.",
        "auth_mode": "pat",
        "note": "API calls will now use the PAT from .env.",
    }
