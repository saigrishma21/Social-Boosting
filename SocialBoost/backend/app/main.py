import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError

APP_NAME = os.getenv("APP_NAME", "SocialBoost API")
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./socialboost.db")

connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, pool_pre_ping=True, connect_args=connect_args)

app = FastAPI(
    title=APP_NAME,
    description="Backend foundation for SocialBoost. Metrics in the mobile app are demo data.",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Restrict to your deployed app domains before production.
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["*"],
)

@app.get("/")
def home():
    return {
        "application": "SocialBoost",
        "message": "Welcome to SocialBoost API",
        "status": "running",
        "docs": "/docs"
    }

@app.get("/health")
def health():
    return {"status": "healthy"}

@app.get("/health/db")
def database_health():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return {"database": "connected", "status": "healthy"}
    except SQLAlchemyError as exc:
        return {"database": "disconnected", "status": "error", "detail": str(exc)}

@app.get("/api/v1/platforms")
def platforms():
    return {
        "items": [
            {"id": "youtube", "name": "YouTube", "integration": "not_connected"},
            {"id": "instagram", "name": "Instagram", "integration": "not_connected"},
            {"id": "facebook", "name": "Facebook", "integration": "not_connected"}
        ]
    }

@app.get("/api/v1/dashboard")
def dashboard():
    return {
        "data_source": "demo",
        "metrics": {
            "followers": 12500,
            "views": 85200,
            "likes": 8450,
            "engagement_rate": 6.8
        },
        "notice": "Connect approved social accounts to replace demo metrics with live insights."
    }
