
import os
import base64
import hashlib

from cryptography.fernet import Fernet, InvalidToken


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

TOKEN_ENCRYPTION_KEY = os.getenv(
    "TOKEN_ENCRYPTION_KEY",
    ""
).strip()


# --------------------------------------------------
# ENCRYPTION INITIALIZATION
# --------------------------------------------------

def get_fernet() -> Fernet:
    """
    Initialize Fernet using a securely supplied key.

    The key must be generated separately and stored
    in AWS Secrets Manager in production.
    """

    if not TOKEN_ENCRYPTION_KEY:
        raise RuntimeError(
            "TOKEN_ENCRYPTION_KEY environment variable is missing"
        )

    try:
        key = TOKEN_ENCRYPTION_KEY.encode("utf-8")
        return Fernet(key)

    except (ValueError, TypeError):
        raise RuntimeError(
            "TOKEN_ENCRYPTION_KEY is invalid. "
            "Provide a valid Fernet key."
        )


# --------------------------------------------------
# ENCRYPT FACEBOOK PAGE TOKEN
# --------------------------------------------------

def encrypt_token(plain_token: str) -> str:
    """
    Encrypt a Facebook access token before database storage.
    """

    if not isinstance(plain_token, str) or not plain_token.strip():
        raise ValueError("Access token cannot be empty")

    encrypted = get_fernet().encrypt(
        plain_token.encode("utf-8")
    )

    return encrypted.decode("utf-8")


# --------------------------------------------------
# DECRYPT FACEBOOK PAGE TOKEN
# --------------------------------------------------

def decrypt_token(encrypted_token: str) -> str:
    """
    Decrypt a stored Facebook access token.

    Invalid or corrupted ciphertext raises an error.
    """

    if not isinstance(encrypted_token, str) or not encrypted_token.strip():
        raise ValueError("Encrypted token cannot be empty")

    try:
        decrypted = get_fernet().decrypt(
            encrypted_token.encode("utf-8")
        )

        return decrypted.decode("utf-8")

    except (InvalidToken, UnicodeDecodeError, ValueError):
        raise ValueError(
            "Unable to decrypt stored access token"
        )


# --------------------------------------------------
# KEY VALIDATION
# --------------------------------------------------

def validate_encryption_configuration():
    """
    Validate the configured Fernet key.
    """

    get_fernet()
