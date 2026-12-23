
import pytest

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app, limiter
from app.database import Base, get_db
from app import security


# --------------------------------------------------
# TEST DATABASE CONFIGURATION
# --------------------------------------------------

TEST_DATABASE_URL = "sqlite://"

test_engine = create_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool
)

TestingSessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=test_engine
)


# --------------------------------------------------
# TEST CLIENT FIXTURE
# --------------------------------------------------

@pytest.fixture
def client(monkeypatch):

    # Use a test-only JWT secret
    monkeypatch.setattr(
        security,
        "JWT_SECRET",
        "test-only-secret-key-with-more-than-32-bytes"
    )

    # Reset rate limits before every test
    limiter.reset()

    # Create isolated test database tables
    Base.metadata.create_all(bind=test_engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    try:
        with TestClient(app) as test_client:
            yield test_client

    finally:
        app.dependency_overrides.clear()

        # Clear rate-limit counters after every test
        limiter.reset()

        # Remove test database tables
        Base.metadata.drop_all(bind=test_engine)


# --------------------------------------------------
# HEALTH CHECK TEST
# --------------------------------------------------

def test_health_check(client):

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


# --------------------------------------------------
# USER REGISTRATION TEST
# --------------------------------------------------

def test_user_registration(client):

    response = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "SocialBoost Tester",
            "email": "tester@example.com",
            "password": "StrongPassword123!"
        }
    )

    assert response.status_code == 201
    assert response.json()["email"] == "tester@example.com"
    assert "password_hash" not in response.json()


# --------------------------------------------------
# DUPLICATE REGISTRATION TEST
# --------------------------------------------------

def test_duplicate_registration(client):

    payload = {
        "full_name": "SocialBoost Tester",
        "email": "duplicate@example.com",
        "password": "StrongPassword123!"
    }

    first = client.post(
        "/api/v1/auth/register",
        json=payload
    )

    second = client.post(
        "/api/v1/auth/register",
        json=payload
    )

    assert first.status_code == 201
    assert second.status_code == 409


# --------------------------------------------------
# SUCCESSFUL LOGIN TEST
# --------------------------------------------------

def test_successful_login(client):

    client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Login Tester",
            "email": "login@example.com",
            "password": "StrongPassword123!"
        }
    )

    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "login@example.com",
            "password": "StrongPassword123!"
        }
    )

    assert response.status_code == 200
    assert response.json()["token_type"] == "bearer"
    assert response.json()["access_token"]


# --------------------------------------------------
# INVALID PASSWORD TEST
# --------------------------------------------------

def test_invalid_password(client):

    client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Login Tester",
            "email": "wrong@example.com",
            "password": "StrongPassword123!"
        }
    )

    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "wrong@example.com",
            "password": "IncorrectPassword123!"
        }
    )

    assert response.status_code == 401


# --------------------------------------------------
# AUTHENTICATED PROFILE TEST
# --------------------------------------------------

def test_authenticated_profile(client):

    registration = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Profile Tester",
            "email": "profile@example.com",
            "password": "StrongPassword123!"
        }
    )

    assert registration.status_code == 201

    login = client.post(
        "/api/v1/auth/login",
        json={
            "email": "profile@example.com",
            "password": "StrongPassword123!"
        }
    )

    assert login.status_code == 200

    token = login.json()["access_token"]

    response = client.get(
        "/api/v1/auth/me",
        headers={
            "Authorization": f"Bearer {token}"
        }
    )

    assert response.status_code == 200
    assert response.json()["email"] == "profile@example.com"


# --------------------------------------------------
# UNAUTHENTICATED PROFILE TEST
# --------------------------------------------------

def test_profile_without_token(client):

    response = client.get("/api/v1/auth/me")

    assert response.status_code == 401


# --------------------------------------------------
# REGISTRATION RATE LIMIT TEST
# --------------------------------------------------

def test_registration_rate_limit(client):

    payload = {
        "full_name": "Rate Limit Tester",
        "email": "ratelimit@example.com",
        "password": "StrongPassword123!"
    }

    responses = []

    # Send six requests from the same test client IP
    for _ in range(6):
        response = client.post(
            "/api/v1/auth/register",
            json=payload
        )
        responses.append(response)

    # First five requests must not be rate limited
    assert all(
        response.status_code != 429
        for response in responses[:5]
    )

    # Sixth request must be rate limited
    assert responses[5].status_code == 429


# --------------------------------------------------
# LOGIN RATE LIMIT TEST
# --------------------------------------------------

def test_login_rate_limit(client):

    # Create a test user
    registration = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Login Rate Tester",
            "email": "loginratelimit@example.com",
            "password": "StrongPassword123!"
        }
    )

    assert registration.status_code == 201

    login_payload = {
        "email": "loginratelimit@example.com",
        "password": "StrongPassword123!"
    }

    responses = []

    # Send six login requests from the same test client IP
    for _ in range(6):
        response = client.post(
            "/api/v1/auth/login",
            json=login_payload
        )
        responses.append(response)

    # First five requests must be allowed
    assert all(
        response.status_code == 200
        for response in responses[:5]
    )

    # Sixth request must be rate limited
    assert responses[5].status_code == 429
