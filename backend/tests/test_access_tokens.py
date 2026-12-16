"""Access-token handling, role checks and WebSocket authentication."""

from datetime import datetime, timedelta, timezone

import jwt
import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

import auth
import main
from tests.helpers import access_token, auth_headers, create_user

client = TestClient(main.app)


def bearer(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def encode(claims: dict, key: str = None) -> str:
    claims = {"exp": datetime.now(timezone.utc) + timedelta(minutes=5), **claims}
    return jwt.encode(claims, key or auth.SECRET_KEY, algorithm=auth.ALGORITHM)


def test_access_token_authenticates_rest_request():
    create_user("regular-user")
    response = client.get("/subscriptions", headers=auth_headers("regular-user"))
    assert response.status_code == 200


def test_missing_token_is_rejected():
    assert client.get("/subscriptions").status_code == 401


def test_expired_access_token_is_rejected():
    create_user("regular-user")
    token = access_token("regular-user", expires_delta=timedelta(seconds=-1))
    assert client.get("/subscriptions", headers=bearer(token)).status_code == 401


@pytest.mark.parametrize(
    "claims",
    [
        {"sub": "regular-user"},
        {"sub": "regular-user", "token_use": "something-else"},
        {"token_use": auth.TOKEN_USE_ACCESS},
    ],
    ids=["missing-purpose", "wrong-purpose", "missing-subject"],
)
def test_malformed_claims_are_rejected(claims):
    create_user("regular-user")
    assert client.get("/subscriptions", headers=bearer(encode(claims))).status_code == 401


def test_token_signed_with_another_key_is_rejected():
    create_user("regular-user")
    token = encode(
        {"sub": "regular-user", "token_use": auth.TOKEN_USE_ACCESS},
        key="a-different-signing-key-for-tests",
    )
    assert client.get("/subscriptions", headers=bearer(token)).status_code == 401


def test_token_for_unknown_user_is_rejected():
    assert client.get("/subscriptions", headers=auth_headers("ghost")).status_code == 401


def test_only_access_tokens_can_be_issued():
    with pytest.raises(ValueError):
        auth.create_access_token({"sub": "regular-user", "token_use": "other"})


def test_admin_endpoint_requires_admin_role():
    create_user("regular-user")
    create_user("admin-user", role_name="ADMIN")

    user_response = client.get("/generator/status", headers=auth_headers("regular-user"))
    admin_response = client.get(
        "/generator/status", headers=auth_headers("admin-user", "ADMIN")
    )

    assert user_response.status_code == 403
    assert admin_response.status_code == 200
    assert admin_response.json() == {"enabled": False, "running": False}


def test_generator_endpoints_are_disabled_by_default():
    create_user("admin-user", role_name="ADMIN")
    headers = auth_headers("admin-user", "ADMIN")
    assert client.post("/start-generator", headers=headers).status_code == 404
    assert client.post("/stop-generator", headers=headers).status_code == 404


def test_websocket_rejects_invalid_token():
    with pytest.raises(WebSocketDisconnect):
        with client.websocket_connect("/ws?token=not-a-token"):
            pytest.fail("An invalid token opened the WebSocket")


def test_websocket_accepts_access_token():
    with client.websocket_connect(f"/ws?token={access_token('regular-user')}"):
        pass


@pytest.mark.parametrize(
    "method,path",
    [
        ("post", "/auth/verify-email"),
        ("post", "/auth/verify-security"),
        ("post", "/auth/forgot-password"),
        ("post", "/auth/reset-password"),
        ("get", "/admin/flagged-users"),
    ],
)
def test_removed_endpoints_are_not_served(method, path):
    assert getattr(client, method)(path).status_code == 404
