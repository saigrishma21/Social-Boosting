
import os

from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker
from sqlalchemy.exc import SQLAlchemyError
from fastapi import HTTPException


# ==========================================
# SOCIALBOOST DATABASE CONFIGURATION
# ==========================================

DATABASE_URL = os.getenv("DATABASE_URL")

engine = None
SessionLocal = None

Base = declarative_base()


if DATABASE_URL:

    # Normalize PostgreSQL connection URLs
    if DATABASE_URL.startswith("postgres://"):
        DATABASE_URL = DATABASE_URL.replace(
            "postgres://",
            "postgresql+psycopg://",
            1
        )

    elif DATABASE_URL.startswith("postgresql://"):
        DATABASE_URL = DATABASE_URL.replace(
            "postgresql://",
            "postgresql+psycopg://",
            1
        )

    # SQLite configuration for local development
    if DATABASE_URL.startswith("sqlite"):
        engine = create_engine(
            DATABASE_URL,
            connect_args={"check_same_thread": False}
        )

    # PostgreSQL configuration for AWS RDS
    elif DATABASE_URL.startswith("postgresql+psycopg://"):
        engine = create_engine(
            DATABASE_URL,
            pool_pre_ping=True,
            pool_size=5,
            max_overflow=5,
            pool_recycle=1800,
            connect_args={
                "connect_timeout": 10,
                "sslmode": "require"
            }
        )

    else:
        raise RuntimeError(
            "Unsupported DATABASE_URL configuration"
        )

    SessionLocal = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=engine
    )


# ==========================================
# DATABASE SESSION MANAGEMENT
# ==========================================

def get_db():

    if SessionLocal is None:
        raise HTTPException(
            status_code=503,
            detail="Database is not configured"
        )

    db = SessionLocal()

    try:
        yield db

    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=503,
            detail="Database operation failed"
        )

    finally:
        db.close()
