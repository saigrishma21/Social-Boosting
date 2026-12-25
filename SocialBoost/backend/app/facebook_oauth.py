
import os
import secrets
import hashlib

from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode

import httpx

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status,
)
from fastapi.security import (
    HTTPBearer,
    HTTPAuthorizationCredentials,
)

from sqlalchemy import select
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError

from .database import get_db
from .models import User, FacebookPage, FacebookOAuthState
from .security import decode_access_token
from .token_encryption import encrypt_token, validate_encryption_configuration


# --------------------------------------------------
# ROUTER AND CONFIGURATION
# --------------------------------------------------

router = APIRouter(
    prefix="/api/v1/facebook",
    tags=["Facebook"]
)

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

# Permissions currently selected in Meta Login Configuration.
FACEBOOK_PERMISSIONS = [
    "pages_show_list",
    "pages_read_engagement",
]

STATE_MAX_AGE_SECONDS = 600

bearer_scheme = HTTPBearer(auto_error=False)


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
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Facebook integration is not configured"
        )

    if not FACEBOOK_GRAPH_API_VERSION.startswith("v"):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Invalid Facebook Graph API version"
        )

    if len(FACEBOOK_STATE_SECRET.encode("utf-8")) < 32:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Facebook OAuth state secret is invalid"
        )

    if APP_ENV == "production" and not FACEBOOK_REDIRECT_URI.startswith("https://"):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Production Facebook redirect URI must use HTTPS"
        )


# --------------------------------------------------
# SOCIALBOOST USER AUTHENTICATION
# --------------------------------------------------

def get_authenticated_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: Session = Depends(get_db),
):

    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"}
        )

    payload = decode_access_token(credentials.credentials)

    if not payload or not payload.get("sub"):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired SocialBoost token",
            headers={"WWW-Authenticate": "Bearer"}
        )

    try:
        user_id = int(payload["sub"])
    except (ValueError, TypeError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token"
        )

    user = db.get(User, user_id)

    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account unavailable"
        )

    return user


# --------------------------------------------------
# OAUTH STATE HELPERS
# --------------------------------------------------

def generate_state():
    return secrets.token_urlsafe(48)


def hash_state(state: str) -> str:
    return hashlib.sha256(
        state.encode("utf-8")
    ).hexdigest()


# --------------------------------------------------
# START FACEBOOK LOGIN
# --------------------------------------------------

@router.get("/connect")
def facebook_connect(
    current_user: User = Depends(get_authenticated_user),
    db: Session = Depends(get_db),
):

    validate_facebook_configuration()

    state = generate_state()
    state_hash = hash_state(state)

    now = datetime.now(timezone.utc)

    oauth_state = FacebookOAuthState(
        state_hash=state_hash,
        user_id=current_user.id,
        created_at=now,
        expires_at=now + timedelta(seconds=STATE_MAX_AGE_SECONDS),
    )

    try:
        db.add(oauth_state)
        db.commit()

    except SQLAlchemyError:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to initialize Facebook authorization"
        )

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

    return {
        "status": "ready",
        "platform": "facebook",
        "authorization_url": authorization_url + "?" + urlencode(params),
        "expires_in": STATE_MAX_AGE_SECONDS,
    }


# --------------------------------------------------
# CONSUME OAUTH STATE
# --------------------------------------------------

def consume_oauth_state(
    state: str,
    db: Session,
):

    state_hash = hash_state(state)

    now = datetime.now(timezone.utc)

    oauth_state = db.scalar(
        select(FacebookOAuthState)
        .where(FacebookOAuthState.state_hash == state_hash)
        .with_for_update()
    )

    if not oauth_state:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired Facebook authorization state"
        )

    expires_at = oauth_state.expires_at

    # Handle databases that return a naive datetime.
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)

    if oauth_state.consumed_at is not None or expires_at <= now:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Facebook authorization state has expired or was already used"
        )

    user = db.get(User, oauth_state.user_id)

    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="SocialBoost user account unavailable"
        )

    oauth_state.consumed_at = now

    try:
        db.commit()

    except SQLAlchemyError:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to validate Facebook authorization"
        )

    return user


# --------------------------------------------------
# FACEBOOK OAUTH CALLBACK
# --------------------------------------------------

@router.get("/callback")
async def facebook_callback(
    code: str = None,
    state: str = None,
    error: str = None,
    db: Session = Depends(get_db),
):

    validate_facebook_configuration()

    if not state:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Missing Facebook authorization state"
        )

    # Validate and consume state before processing the callback.
    current_user = consume_oauth_state(state, db)

    if error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Facebook authorization was not completed"
        )

    if not code:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Missing Facebook authorization code"
        )

    try:
        validate_encryption_configuration()

    except RuntimeError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Facebook token encryption is not configured"
        )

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

    graph_base = FACEBOOK_GRAPH_URL.format(
        FACEBOOK_GRAPH_API_VERSION
    )

    try:
        async with httpx.AsyncClient(timeout=20.0) as client:

            # Exchange authorization code.
            token_response = await client.get(
                token_url,
                params=token_params
            )

            token_response.raise_for_status()

            token_data = token_response.json()

            user_access_token = token_data.get("access_token")

            if not user_access_token:
                raise HTTPException(
                    status_code=status.HTTP_502_BAD_GATEWAY,
                    detail="Facebook did not return an access token"
                )

            # Retrieve Pages managed by the Facebook user.
            pages_response = await client.get(
                graph_base + "/me/accounts",
                params={
                    "fields": "id,name,category,access_token",
                    "access_token": user_access_token,
                }
            )

            pages_response.raise_for_status()

            pages_data = pages_response.json()

    except httpx.HTTPStatusError:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Facebook API rejected the authorization request"
        )

    except httpx.RequestError:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Unable to connect to Facebook"
        )

    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Facebook returned an invalid response"
        )

    facebook_pages = pages_data.get("data")

    if not isinstance(facebook_pages, list):
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Facebook returned an invalid Pages response"
        )

    saved_pages = []

    try:
        for page in facebook_pages:

            page_id = page.get("id")
            page_name = page.get("name")
            page_access_token = page.get("access_token")

            if not page_id or not page_name or not page_access_token:
                raise HTTPException(
                    status_code=status.HTTP_502_BAD_GATEWAY,
                    detail="Facebook returned incomplete Page information"
                )

            encrypted_token = encrypt_token(page_access_token)

            existing_page = db.scalar(
                select(FacebookPage).where(
                    FacebookPage.user_id == current_user.id,
                    FacebookPage.page_id == str(page_id)
                )
            )

            if existing_page:

                existing_page.page_name = page_name
                existing_page.category = page.get("category")
                existing_page.encrypted_access_token = encrypted_token
                existing_page.is_active = True

            else:

                new_page = FacebookPage(
                    user_id=current_user.id,
                    page_id=str(page_id),
                    page_name=page_name,
                    category=page.get("category"),
                    encrypted_access_token=encrypted_token,
                    is_active=True,
                )

                db.add(new_page)

            saved_pages.append({
                "page_id": str(page_id),
                "page_name": page_name,
                "category": page.get("category"),
            })

        db.commit()

    except HTTPException:
        db.rollback()
        raise

    except SQLAlchemyError:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to save Facebook Pages"
        )

    except (RuntimeError, ValueError):
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to securely process Facebook Page tokens"
        )

    return {
        "status": "connected",
        "platform": "facebook",
        "message": "Facebook Pages connected successfully",
        "pages": saved_pages,
        "page_count": len(saved_pages),
    }


# --------------------------------------------------
# GET CONNECTED FACEBOOK PAGES
# --------------------------------------------------

@router.get("/pages")
def get_facebook_pages(
    current_user: User = Depends(get_authenticated_user),
    db: Session = Depends(get_db),
):

    pages = db.scalars(
        select(FacebookPage).where(
            FacebookPage.user_id == current_user.id,
            FacebookPage.is_active.is_(True)
        )
    ).all()

    return {
        "platform": "facebook",
        "pages": [
            {
                "page_id": page.page_id,
                "page_name": page.page_name,
                "category": page.category,
                "connected_at": page.created_at,
            }
            for page in pages
        ],
        "page_count": len(pages),
    }
