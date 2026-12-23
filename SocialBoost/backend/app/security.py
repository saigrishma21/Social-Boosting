
import os
import secrets

from datetime import datetime, timedelta, timezone

import jwt
from pwdlib import PasswordHash


# --------------------------------------------------
# JWT CONFIGURATION
# --------------------------------------------------

JWT_SECRET = os.getenv("JWT_SECRET_KEY", "")

JWT_ALGORITHM = "HS256"

JWT_ISSUER = "socialboost-api"

JWT_AUDIENCE = "socialboost-mobile"

ACCESS_TOKEN_EXPIRE_MINUTES = 30


# --------------------------------------------------
# SECURITY CONFIGURATION VALIDATION
# --------------------------------------------------

def validate_security_configuration():
    if not JWT_SECRET:
        raise RuntimeError(
            "JWT_SECRET_KEY environment variable is missing"
        )

    if len(JWT_SECRET.encode("utf-8")) < 32:
        raise RuntimeError(
            "JWT_SECRET_KEY must contain at least 32 bytes"
        )


# --------------------------------------------------
# PASSWORD HASHING
# --------------------------------------------------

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


# --------------------------------------------------
# JWT TOKEN GENERATION
# --------------------------------------------------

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
        "iss": JWT_ISSUER,
        "aud": JWT_AUDIENCE
    }

    return jwt.encode(
        payload,
        JWT_SECRET,
        algorithm=JWT_ALGORITHM
    )


# --------------------------------------------------
# JWT TOKEN VALIDATION
# --------------------------------------------------

def decode_access_token(token: str):

    if not JWT_SECRET:
        return None

    try:
        payload = jwt.decode(
            token,
            JWT_SECRET,
            algorithms=[JWT_ALGORITHM],
            issuer=JWT_ISSUER,
            audience=JWT_AUDIENCE,
            options={
                "require": [
                    "sub",
                    "exp",
                    "iat",
                    "jti",
                    "iss",
                    "aud"
                ]
            }
        )

        # Validate that the subject is a positive user ID
        user_id = int(payload["sub"])

        if user_id <= 0:
            return None

        # Validate that the token identifier is present
        if not isinstance(payload["jti"], str) or not payload["jti"]:
            return None

        return payload

    except (
        jwt.InvalidTokenError,
        ValueError,
        TypeError,
        KeyError
    ):
        return None
