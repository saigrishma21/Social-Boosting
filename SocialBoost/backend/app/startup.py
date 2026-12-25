
import json
import logging
import os
import sys

import boto3
import uvicorn
from sqlalchemy.engine import URL
from cryptography.fernet import Fernet


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("socialboost.startup")

AWS_REGION = "eu-west-2"
SECRET_ID = "socialboost/database/credentials"


def load_secrets():
    """Load production configuration from AWS Secrets Manager."""

    client = boto3.client(
        "secretsmanager",
        region_name=AWS_REGION
    )

    response = client.get_secret_value(
        SecretId=SECRET_ID
    )

    secret = json.loads(response["SecretString"])

    required_fields = [
        "username",
        "password",
        "host",
        "port",
        "dbname",
        "JWT_SECRET_KEY",
        "TOKEN_ENCRYPTION_KEY",
        "META_APP_ID",
        "META_APP_SECRET",
        "META_CONFIG_ID",
        "FACEBOOK_REDIRECT_URI",
        "FACEBOOK_GRAPH_API_VERSION",
        "FACEBOOK_STATE_SECRET"
    ]

    missing = [
        field for field in required_fields
        if not secret.get(field)
    ]

    if missing:
        raise RuntimeError(
            "Missing required configuration fields: "
            + ", ".join(missing)
        )

    # Configure database connection.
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

    # Configure application security.
    os.environ["JWT_SECRET_KEY"] = secret["JWT_SECRET_KEY"]
    os.environ["TOKEN_ENCRYPTION_KEY"] = secret["TOKEN_ENCRYPTION_KEY"]
    os.environ["APP_ENV"] = "production"

    if len(secret["JWT_SECRET_KEY"].encode("utf-8")) < 32:
        raise RuntimeError("JWT signing key is too short")

    # Validate the Fernet encryption key without displaying it.
    Fernet(secret["TOKEN_ENCRYPTION_KEY"].encode("utf-8"))

    # Load Facebook OAuth configuration.
    facebook_fields = [
        "META_APP_ID",
        "META_APP_SECRET",
        "META_CONFIG_ID",
        "FACEBOOK_REDIRECT_URI",
        "FACEBOOK_GRAPH_API_VERSION",
        "FACEBOOK_STATE_SECRET"
    ]

    for field in facebook_fields:
        os.environ[field] = str(secret[field]).strip()

    # Validate Facebook configuration.
    if not os.environ["FACEBOOK_REDIRECT_URI"].startswith("https://"):
        raise RuntimeError(
            "FACEBOOK_REDIRECT_URI must use HTTPS in production"
        )

    if not os.environ["FACEBOOK_GRAPH_API_VERSION"].startswith("v"):
        raise RuntimeError(
            "FACEBOOK_GRAPH_API_VERSION must start with 'v'"
        )

    if len(os.environ["FACEBOOK_STATE_SECRET"].encode("utf-8")) < 32:
        raise RuntimeError(
            "FACEBOOK_STATE_SECRET must contain at least 32 bytes"
        )

    logger.info(
        "Production database, security and Facebook configuration loaded successfully."
    )


def main():
    try:
        load_secrets()

        if len(sys.argv) > 1 and sys.argv[1] == "migrate":
            from alembic import command
            from alembic.config import Config

            config = Config("alembic.ini")
            command.upgrade(config, "head")

            logger.info("Database migrations completed.")
            return

        logger.info("Starting SocialBoost API.")

        uvicorn.run(
            "app.main:app",
            host="0.0.0.0",
            port=int(os.getenv("API_PORT", "8000")),
            workers=1
        )

    except Exception:
        logger.exception(
            "SocialBoost startup failed. Check configuration and AWS permissions."
        )
        raise


if __name__ == "__main__":
    main()
