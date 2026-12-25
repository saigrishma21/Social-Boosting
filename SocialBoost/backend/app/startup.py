
import json
import logging
import os
import sys

import boto3
import uvicorn

from sqlalchemy.engine import URL
from cryptography.fernet import Fernet

from alembic import command
from alembic.config import Config


# --------------------------------------------------
# APPLICATION CONFIGURATION
# --------------------------------------------------

logging.basicConfig(level=logging.INFO)

logger = logging.getLogger("socialboost.startup")

AWS_REGION = "eu-west-2"
SECRET_ID = "socialboost/database/credentials"

APP_DIR = os.path.dirname(os.path.abspath(__file__))
BACKEND_DIR = os.path.dirname(APP_DIR)

ALEMBIC_CONFIG_PATH = os.path.join(
    BACKEND_DIR,
    "alembic.ini"
)


# --------------------------------------------------
# LOAD AWS SECRET
# --------------------------------------------------

def get_aws_secret():
    """Retrieve production configuration from AWS Secrets Manager."""

    client = boto3.client(
        "secretsmanager",
        region_name=AWS_REGION
    )

    response = client.get_secret_value(
        SecretId=SECRET_ID
    )

    try:
        secret = json.loads(response["SecretString"])
    except (KeyError, json.JSONDecodeError):
        raise RuntimeError(
            "Unable to read the SocialBoost configuration secret"
        )

    if not isinstance(secret, dict):
        raise RuntimeError(
            "SocialBoost configuration secret must be a JSON object"
        )

    return secret


# --------------------------------------------------
# DATABASE CONFIGURATION
# --------------------------------------------------

def load_database_secrets(secret):
    """Load only database credentials."""

    required_fields = [
        "username",
        "password",
        "host",
        "port",
        "dbname"
    ]

    missing = [
        field for field in required_fields
        if not secret.get(field)
    ]

    if missing:
        raise RuntimeError(
            "Missing database configuration fields: "
            + ", ".join(missing)
        )

    database_url = URL.create(
        drivername="postgresql+psycopg",
        username=secret["username"],
        password=secret["password"],
        host=secret["host"],
        port=int(secret["port"]),
        database=secret["dbname"]
    )

    os.environ["DATABASE_URL"] = database_url.render_as_string(
        hide_password=False
    )

    logger.info(
        "Database configuration loaded successfully."
    )


# --------------------------------------------------
# APPLICATION SECURITY CONFIGURATION
# --------------------------------------------------

def load_application_secrets(secret):
    """Load JWT and token encryption configuration."""

    required_fields = [
        "JWT_SECRET_KEY",
        "TOKEN_ENCRYPTION_KEY"
    ]

    missing = [
        field for field in required_fields
        if not secret.get(field)
    ]

    if missing:
        raise RuntimeError(
            "Missing application security fields: "
            + ", ".join(missing)
        )

    jwt_secret = str(secret["JWT_SECRET_KEY"]).strip()
    encryption_key = str(secret["TOKEN_ENCRYPTION_KEY"]).strip()

    if len(jwt_secret.encode("utf-8")) < 32:
        raise RuntimeError(
            "JWT signing key is too short"
        )

    # Validate Fernet key without exposing it.
    Fernet(encryption_key.encode("utf-8"))

    os.environ["JWT_SECRET_KEY"] = jwt_secret
    os.environ["TOKEN_ENCRYPTION_KEY"] = encryption_key
    os.environ["APP_ENV"] = "production"

    logger.info(
        "Application security configuration loaded successfully."
    )


# --------------------------------------------------
# FACEBOOK OAUTH CONFIGURATION
# --------------------------------------------------

def load_facebook_secrets(secret):
    """Load Facebook OAuth configuration."""

    facebook_fields = [
        "META_APP_ID",
        "META_APP_SECRET",
        "META_CONFIG_ID",
        "FACEBOOK_REDIRECT_URI",
        "FACEBOOK_GRAPH_API_VERSION",
        "FACEBOOK_STATE_SECRET"
    ]

    missing = [
        field for field in facebook_fields
        if not secret.get(field)
    ]

    if missing:
        raise RuntimeError(
            "Missing Facebook configuration fields: "
            + ", ".join(missing)
        )

    facebook_values = {
        field: str(secret[field]).strip()
        for field in facebook_fields
    }

    if not facebook_values["FACEBOOK_REDIRECT_URI"].startswith("https://"):
        raise RuntimeError(
            "FACEBOOK_REDIRECT_URI must use HTTPS in production"
        )

    if not facebook_values["FACEBOOK_GRAPH_API_VERSION"].startswith("v"):
        raise RuntimeError(
            "FACEBOOK_GRAPH_API_VERSION must start with 'v'"
        )

    if len(
        facebook_values["FACEBOOK_STATE_SECRET"].encode("utf-8")
    ) < 32:
        raise RuntimeError(
            "FACEBOOK_STATE_SECRET must contain at least 32 bytes"
        )

    for field, value in facebook_values.items():
        os.environ[field] = value

    logger.info(
        "Facebook OAuth configuration loaded successfully."
    )


# --------------------------------------------------
# LOAD COMPLETE APPLICATION CONFIGURATION
# --------------------------------------------------

def load_application_configuration():
    """Load all production configuration before starting FastAPI."""

    secret = get_aws_secret()

    load_database_secrets(secret)
    load_application_secrets(secret)
    load_facebook_secrets(secret)

    logger.info(
        "Complete SocialBoost production configuration loaded."
    )


# --------------------------------------------------
# DATABASE MIGRATIONS
# --------------------------------------------------

def run_database_migrations():
    """Execute Alembic migrations using the backend configuration."""

    if not os.path.isfile(ALEMBIC_CONFIG_PATH):
        raise RuntimeError(
            "Alembic configuration file not found: "
            + ALEMBIC_CONFIG_PATH
        )

    os.chdir(BACKEND_DIR)

    config = Config(ALEMBIC_CONFIG_PATH)

    command.upgrade(config, "head")

    logger.info(
        "Database migrations completed successfully."
    )


# --------------------------------------------------
# APPLICATION STARTUP
# --------------------------------------------------

def main():

    try:

        # Retrieve configuration once.
        secret = get_aws_secret()

        # Database configuration is always required.
        load_database_secrets(secret)

        # Migration execution does not require Facebook secrets.
        if len(sys.argv) > 1 and sys.argv[1] == "migrate":

            os.chdir(BACKEND_DIR)

            run_database_migrations()

            return

        # Load remaining application configuration.
        load_application_secrets(secret)
        load_facebook_secrets(secret)

        logger.info(
            "Starting SocialBoost API."
        )

        # Ensure application modules are imported from backend.
        os.chdir(BACKEND_DIR)

        uvicorn.run(
            "app.main:app",
            host="0.0.0.0",
            port=int(os.getenv("API_PORT", "8000")),
            workers=1
        )

    except Exception:

        logger.exception(
            "SocialBoost startup failed. "
            "Check configuration and AWS permissions."
        )

        raise


# --------------------------------------------------
# ENTRY POINT
# --------------------------------------------------

if __name__ == "__main__":
    main()
