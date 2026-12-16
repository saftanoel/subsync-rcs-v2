"""Registration and username/password login (shared in-memory SQLite setup)."""

from fastapi.testclient import TestClient

import auth
import database
import main
from models_db import UserDB

client = TestClient(main.app)


def register(username="testuser", email="test@example.invalid", password="password-123"):
    return client.post(
        "/auth/register",
        json={"username": username, "email": email, "password": password},
    )


def login(username="testuser", password="password-123"):
    return client.post("/auth/login", data={"username": username, "password": password})


def test_successful_registration_creates_user_role_without_leaking_password():
    response = register()

    assert response.status_code == 200
    data = response.json()
    assert data["username"] == "testuser"
    assert data["email"] == "test@example.invalid"
    assert data["role"] == "USER"
    assert "password" not in data
    assert "hashed_password" not in data
    with database.SessionLocal() as db:
        stored = db.query(UserDB).filter_by(username="testuser").one()
        assert stored.hashed_password != "password-123"
        assert auth.verify_password("password-123", stored.hashed_password)


def test_duplicate_username_is_rejected():
    assert register().status_code == 200
    response = register(email="other@example.invalid")
    assert response.status_code == 400
    assert response.json()["detail"] == "Username already registered"


def test_duplicate_email_is_rejected():
    assert register().status_code == 200
    response = register(username="otheruser")
    assert response.status_code == 400
    assert response.json()["detail"] == "Email already registered"


def test_registration_requires_all_fields():
    response = client.post("/auth/register", json={"username": "incomplete"})
    assert response.status_code == 422


def test_successful_login_returns_working_bearer_token():
    register()
    response = login()

    assert response.status_code == 200
    data = response.json()
    assert data["token_type"] == "bearer"
    claims = auth.decode_access_token(data["access_token"])
    assert claims["sub"] == "testuser"
    assert claims["role"] == "USER"
    authorized = client.get(
        "/subscriptions", headers={"Authorization": f"Bearer {data['access_token']}"}
    )
    assert authorized.status_code == 200


def test_wrong_password_is_rejected():
    register()
    response = login(password="not-the-password")
    assert response.status_code == 401
    assert response.json()["detail"] == "Incorrect username or password"


def test_unknown_user_is_rejected():
    response = login(username="nonexistent")
    assert response.status_code == 401
    assert response.json()["detail"] == "Incorrect username or password"
