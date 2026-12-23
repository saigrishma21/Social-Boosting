
import os
import time
import hmac
import hashlib
import secrets
from urllib.parse import urlencode

import httpx

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import RedirectResponse


# --------------------------------------------------
# FACEBOOK OAUTH CONFIGURATION
# --------------------------------------------------

router = APIRouter(prefix="/api/v1/facebook", tags=["Facebook"])

APP_ENV = os.getenv("APP_ENV", "development").lower()

META_APP_ID = os.getenv("META_APP_ID", "").strip()
META_APP_SECRET = os.getenv("META_APP_SECRET", "").strip()
META_CONFIG_ID = os.getenv("META_CONFIG_ID", "").strip()

FACEBOOK_REDIRECT_URI = os.getenv(
    "FACEBOOK_REDIRECT_URI", ""
).strip()

FACEBOOK_GRAPH_API_VERSION = os.getenv(
    "FACEBOOK_GRAPH_API_VERSION", ""
).strip()

FACEBOOK_STATE_SECRET = os.getenv(
    "FACEBOOK_STATE_SECRET", ""
).strip()

FACEBOOK_AUTHORIZE_URL = "https://www.facebook.com/{}/dialog/oauth"
FACEBOOK_GRAPH_URL = "https://graph.facebook.com/{}"

FACEBOOK_PERMISSIONS = [
    "pages_show_list",
    "pages_read_engagement",
    "read_insights",
]

STATE_COOKIE_NAME = "socialboost_fb_oauth_state"
STATE_MAX_AGE = 600


# --------------------------------------------------
# CONFIGURATION VALIDATION
# --------------------------------------------------

def validate_facebook_configuration():
    required = {
        "META_APP_ID": META_APP_ID,
        "META_APP_SECRET": META_APP_SECRET,
        "META_CONFIG_ID": META_CONFIG_ID,
        "FACEBOOK_REDIRECT_URI": FACEBOOK_REDIRECT_URI,
        "FACEBOOK_GRAPH_API_VERSION": FACEBOOK_GRAPH_API_VERSION,
        "FACEBOOK_STATE_SECRET": FACEBOOK_STATE_SECRET,
    }

    missing = [
        name for name, value in required.items()
        if not value
    ]

    if missing:
        raise HTTPException(
            status_code=503,
            detail="Facebook integration is not configured"
        )

    if not FACEBOOK_GRAPH_API_VERSION.startswith("v"):
        raise HTTPException(
            status_code=503,
            detail="Invalid Facebook Graph API version"
        )

    if len(FACEBOOK_STATE_SECRET.encode("utf-8")) < 32:
        raise HTTPException(
            status_code=503,
            detail="Facebook OAuth state secret must contain at least 32 bytes"
        )

    if APP_ENV == "production" and not FACEBOOK_REDIRECT_URI.startswith(
        "https://"
    ):
        raise HTTPException(
            status_code=503,
            detail="Production Facebook redirect URI must use HTTPS"
        )


# --------------------------------------------------
# OAUTH STATE GENERATION
# --------------------------------------------------

def generate_oauth_state():
    timestamp = str(int(time.time()))
    nonce = secrets.token_urlsafe(32)

    message = f"{timestamp}.{nonce}"

    signature = hmac.new(
        FACEBOOK_STATE_SECRET.encode("utf-8"),
        message.encode("utf-8"),
        hashlib.sha256
    ).hexdigest()

    state = f"{message}.{signature}"

    return state, nonce


# --------------------------------------------------
# OAUTH STATE VALIDATION
# --------------------------------------------------

def validate_oauth_state(state: str, cookie_nonce: str):
    try:
        timestamp, nonce, signature = state.split(".", 2)

        message = f"{timestamp}.{nonce}"

        expected_signature = hmac.new(
            FACEBOOK_STATE_SECRET.encode("utf-8"),
            message.encode("utf-8"),
            hashlib.sha256
        ).hexdigest()

        if not hmac.compare_digest(signature, expected_signature):
            return False

        if not hmac.compare_digest(nonce, cookie_nonce):
            return False

        issued_at = int(timestamp)
        current_time = int(time.time())

        if current_time - issued_at > STATE_MAX_AGE:
            return False

        if issued_at > current_time + 60:
            return False

        return True

    except (ValueError, TypeError):
        return False


# --------------------------------------------------
# START FACEBOOK LOGIN
# --------------------------------------------------

@router.get("/connect")
async def facebook_connect():

    validate_facebook_configuration()

    state, nonce = generate_oauth_state()

    authorization_url = FACEBOOK_AUTHORIZE_URL.format(
        FACEBOOK_GRAPH_API_VERSION
    )

    params = {
        "client_id": META_APP_ID,
        "redirect_uri": FACEBOOK_REDIRECT_URI,
        "config_id": META_CONFIG_ID,
        "response_type": "code",
        "state": state,
        "scope": ",".join(FACEBOOK_PERMISSIONS),
    }

    redirect_url = (
        authorization_url + "?" + urlencode(params)
    )

    response = RedirectResponse(
        url=redirect_url,
        status_code=302
    )

    response.set_cookie(
        key=STATE_COOKIE_NAME,
        value=nonce,
        max_age=STATE_MAX_AGE,
        httponly=True,
        secure=APP_ENV == "production",
        samesite="lax",
        path="/api/v1/facebook/callback"
    )

    return response


# --------------------------------------------------
# FACEBOOK OAUTH CALLBACK
# --------------------------------------------------

@router.get("/callback")
async def facebook_callback(request: Request):

    validate_facebook_configuration()

    state = request.query_params.get("state")
    code = request.query_params.get("code")
    error = request.query_params.get("error")

    response = None

    if error:
        raise HTTPException(
            status_code=400,
            detail="Facebook authorization was not completed"
        )

    if not state or not code:
        raise HTTPException(
            status_code=400,
            detail="Missing OAuth authorization parameters"
        )

    cookie_nonce = request.cookies.get(STATE_COOKIE_NAME)

    if not cookie_nonce or not validate_oauth_state(
        state,
        cookie_nonce
    ):
        raise HTTPException(
            status_code=400,
            detail="Invalid or expired OAuth state"
        )

    # Exchange authorization code for user access token.
    token_url = (
        FACEBOOK_GRAPH_URL.format(FACEBOOK_GRAPH_API_VERSION)
        + "/oauth/access_token"
    )

    token_params = {
        "client_id": META_APP_ID,
        "client_secret": META_APP_SECRET,
        "redirect_uri": FACEBOOK_REDIRECT_URI,
        "code": code,
    }

    try:
        async with httpx.AsyncClient(timeout=20.0) as client:

            token_response = await client.get(
                token_url,
                params=token_params
            )

            token_response.raise_for_status()

            token_data = token_response.json()

            user_access_token = token_data.get("access_token")

            if not user_access_token:
                raise HTTPException(
                    status_code=502,
                    detail="Facebook did not return an access token"
                )

            # Retrieve Pages managed by the authenticated user.
            pages_url = (
                FACEBOOK_GRAPH_URL.format(FACEBOOK_GRAPH_API_VERSION)
                + "/me/accounts"
            )

            pages_response = await client.get(
                pages_url,
                params={
                    "fields": "id,name,category,access_token",
                    "access_token": user_access_token,
                }
            )

            pages_response.raise_for_status()

            pages_data = pages_response.json()

    except httpx.HTTPStatusError:
        raise HTTPException(
            status_code=502,
            detail="Facebook API rejected the authorization request"
        )

    except httpx.RequestError:
        raise HTTPException(
            status_code=502,
            detail="Unable to connect to Facebook"
        )

    except ValueError:
        raise HTTPException(
            status_code=502,
            detail="Facebook returned an invalid response"
        )

    # Do not expose access tokens to the mobile application.
    pages = []

    for page in pages_data.get("data", []):
        pages.append({
            "page_id": page.get("id"),
            "page_name": page.get("name"),
            "category": page.get("category"),
        })

    response = {
        "status": "authorized",
        "platform": "facebook",
        "message": "Facebook authorization completed",
        "pages": pages,
        "page_count": len(pages),
        "next_step": "Securely store Page tokens before enabling Insights",
    }

    result = RedirectResponse(
        url="/",
        status_code=303
    )

    result.delete_cookie(
        key=STATE_COOKIE_NAME,
        path="/api/v1/facebook/callback"
    )

    # This initial callback is a preparation stage.
    # Persistent encrypted token storage will be added next.
    # Never return user or Page access tokens to the mobile app.

    return response
