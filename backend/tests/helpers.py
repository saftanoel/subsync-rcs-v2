"""Helpers shared by backend tests (imported after conftest configures the app)."""

import uuid
from typing import Dict

import auth
import database
from models_db import RoleDB, UserDB

TEST_PASSWORD = "test-password"


def create_user(username: str, role_name: str = "USER", password: str = TEST_PASSWORD) -> str:
    with database.SessionLocal() as db:
        role = db.query(RoleDB).filter_by(name=role_name).first()
        if role is None:
            role = RoleDB(id=str(uuid.uuid4()), name=role_name)
            db.add(role)
            db.flush()
        user = UserDB(
            id=str(uuid.uuid4()),
            username=username,
            email=f"{username}@example.invalid",
            hashed_password=auth.get_password_hash(password),
            role=role,
        )
        db.add(user)
        db.commit()
        return user.id


def access_token(username: str, role_name: str = "USER", **kwargs) -> str:
    return auth.create_access_token({"sub": username, "role": role_name}, **kwargs)


def auth_headers(username: str, role_name: str = "USER") -> Dict[str, str]:
    return {"Authorization": f"Bearer {access_token(username, role_name)}"}
