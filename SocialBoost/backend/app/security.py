
import os
import secrets

from datetime import datetime, timedelta, timezone

import jwt
from pwdlib import PasswordHash


# ==========================================
# SOCIALBOOST SECURITY CONFIGURATION
# ==========================================

JWT_SECRET = os.getenv("JWT_SECRET_KEY", "")

JWT_ALGORITHM = "HS256"

ACCESS_TOKEN_EXPIRE_MINUTES = 30


# ==========================================
# SECURITY VALIDATION
# ==========================================

def validate_security_configuration():

    if not JWT_SECRET:
        raise RuntimeError(
            "JWT_SECRET_KEY environment variable is missing"
        )

    if len(JWT_SECRET.encode("utf-8")) < 32:
        raise RuntimeError(
            "JWT_SECRET_KEY must contain at least 32 bytes"
        )


# ==========================================
# PASSWORD HASHING
# ==========================================

password_hash = PasswordHash.recommended()


def hash_password(password: str) -> str:

    return password_hash.hash(password)


def verify_password(
    plain_password: str,
    hashed_password: str
) -> bool:

    try:
        return password_hash.verify(
            plain_password,
            hashed_password
        )
    except (ValueError, TypeError):
        return False


# ==========================================
# JWT TOKEN GENERATION
# ==========================================

def create_access_token(user_id: int) -> str:

    validate_security_configuration()

    now = datetime.now(timezone.utc)

    expires = now + timedelta(
        minutes=ACCESS_TOKEN_EXPIRE_MINUTES
    )

    payload = {
        "sub": str(user_id),
        "iat": now,
        "exp": expires,
        "jti": secrets.token_urlsafe(16),
        "iss": "socialboost-api",
        "aud": "socialboost-mobile"
    }

    return jwt.encode(
        payload,
        JWT_SECRET,
        algorithm=JWT_ALGORITHM
    )


# ==========================================
# JWT TOKEN VALIDATION
# ==========================================

def decode_access_token(token: str):

    if not JWT_SECRET:
        return None

    try:

        return jwt.decode(
            token,
            JWT_SECRET,
            algorithms=[JWT_ALGORITHM],
            issuer="socialboost-api",
            audience="socialboost-mobile",
            options={
                "require": [
                    "sub",
                    "exp",
                    "iat",
                    "iss",
                    "aud"
                ]
            }
        )

    except jwt.InvalidTokenError:
        return None
