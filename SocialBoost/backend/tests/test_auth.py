
import pytest

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.database import Base, get_db
from app import security

# Use an isolated in-memory database for tests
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


@pytest.fixture
def client(monkeypatch):

    monkeypatch.setattr(
        security,
        "JWT_SECRET",
        "test-only-secret-key-with-more-than-32-bytes"
    )

    Base.metadata.create_all(bind=test_engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=test_engine)


def test_health_check(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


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


def test_authenticated_profile(client):

    client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Profile Tester",
            "email": "profile@example.com",
            "password": "StrongPassword123!"
        }
    )

    login = client.post(
        "/api/v1/auth/login",
        json={
            "email": "profile@example.com",
            "password": "StrongPassword123!"
        }
    )

    token = login.json()["access_token"]

    response = client.get(
        "/api/v1/auth/me",
        headers={
            "Authorization": f"Bearer {token}"
        }
    )

    assert response.status_code == 200
    assert response.json()["email"] == "profile@example.com"


def test_profile_without_token(client):

    response = client.get("/api/v1/auth/me")

    assert response.status_code == 401
