"""Subscription CRUD tests using the shared in-memory SQLite setup (see conftest.py)."""

import json
import math

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import SQLAlchemyError

import database
import main
from models_db import SubscriptionDB
from tests.helpers import auth_headers as access_headers
from tests.helpers import create_user

TestSessionLocal = database.SessionLocal
client = TestClient(main.app)

VALID_SUBSCRIPTION = {
    "serviceName": "Video Plan",
    "category": "Entertainment",
    "monthlyCost": 12.5,
    "billingCycle": "Monthly",
    "nextPayment": "2026-12-01",
    "valueRating": 4,
}


def create_subscription(user_id: str, subscription_id: str, service_name="Video Plan"):
    with TestSessionLocal() as db:
        subscription = SubscriptionDB(
            id=subscription_id,
            user_id=user_id,
            **{**VALID_SUBSCRIPTION, "serviceName": service_name},
        )
        db.add(subscription)
        db.commit()
        return subscription


def test_user_can_create_list_update_and_delete_owned_subscription():
    user_a_id = create_user("user-a")
    user_b_id = create_user("user-b")
    create_subscription(user_b_id, "sub-b", "Other Plan")
    headers = access_headers("user-a")

    created = client.post("/subscriptions", headers=headers, json=VALID_SUBSCRIPTION)
    assert created.status_code == 201
    created_data = created.json()
    created_id = created_data["id"]
    assert created_data["serviceName"] == "Video Plan"
    assert created_data["payments"] == []

    with TestSessionLocal() as db:
        persisted = db.query(SubscriptionDB).filter_by(id=created_id).one()
        assert persisted.user_id == user_a_id
        assert persisted.monthlyCost == 12.5

    listed = client.get("/subscriptions", headers=headers)
    assert listed.status_code == 200
    assert [item["id"] for item in listed.json()] == [created_id]

    updated = client.put(
        f"/subscriptions/{created_id}",
        headers=headers,
        json={"serviceName": "Updated Plan", "monthlyCost": 18.25},
    )
    assert updated.status_code == 200
    assert updated.json()["serviceName"] == "Updated Plan"
    assert updated.json()["monthlyCost"] == 18.25
    with TestSessionLocal() as db:
        persisted = db.query(SubscriptionDB).filter_by(id=created_id).one()
        assert persisted.serviceName == "Updated Plan"
        assert persisted.monthlyCost == 18.25

    deleted = client.delete(f"/subscriptions/{created_id}", headers=headers)
    assert deleted.status_code == 204
    with TestSessionLocal() as db:
        assert db.query(SubscriptionDB).filter_by(id=created_id).first() is None
        assert db.query(SubscriptionDB).filter_by(id="sub-b").one().user_id == user_b_id


def test_user_cannot_read_update_or_delete_another_users_subscription():
    user_a_id = create_user("user-a")
    user_b_id = create_user("user-b")
    create_subscription(user_b_id, "sub-b", "Private Plan")
    headers = access_headers("user-a")

    read = client.get("/subscriptions/sub-b", headers=headers)
    update = client.put(
        "/subscriptions/sub-b", headers=headers, json={"serviceName": "Changed"}
    )
    delete = client.delete("/subscriptions/sub-b", headers=headers)

    assert read.status_code == 404
    assert update.status_code == 404
    assert delete.status_code == 404
    with TestSessionLocal() as db:
        persisted = db.query(SubscriptionDB).filter_by(id="sub-b").one()
        assert persisted.user_id == user_b_id
        assert persisted.user_id != user_a_id
        assert persisted.serviceName == "Private Plan"


def test_client_cannot_choose_subscription_owner():
    user_a_id = create_user("user-a")
    create_user("user-b")
    forged_payload = {**VALID_SUBSCRIPTION, "user_id": "user-b"}

    response = client.post(
        "/subscriptions", headers=access_headers("user-a"), json=forged_payload
    )

    assert response.status_code == 422
    with TestSessionLocal() as db:
        assert db.query(SubscriptionDB).count() == 0

    created = client.post(
        "/subscriptions", headers=access_headers("user-a"), json=VALID_SUBSCRIPTION
    )
    assert created.status_code == 201
    with TestSessionLocal() as db:
        assert db.query(SubscriptionDB).one().user_id == user_a_id


@pytest.mark.parametrize(
    "changes",
    [
        {"serviceName": "   "},
        {"category": " "},
        {"monthlyCost": 0},
        {"monthlyCost": -1},
        {"monthlyCost": float("nan")},
        {"billingCycle": "Daily"},
        {"nextPayment": "2026-02-30"},
        {"valueRating": 6},
    ],
)
def test_invalid_subscription_data_is_rejected_without_writes(changes):
    create_user("user-a")
    payload = {**VALID_SUBSCRIPTION, **changes}
    headers = access_headers("user-a")
    if isinstance(payload.get("monthlyCost"), float) and math.isnan(payload["monthlyCost"]):
        headers["Content-Type"] = "application/json"
        response = client.post(
            "/subscriptions", headers=headers, content=json.dumps(payload, allow_nan=True)
        )
    else:
        response = client.post("/subscriptions", headers=headers, json=payload)

    assert response.status_code == 422
    with TestSessionLocal() as db:
        assert db.query(SubscriptionDB).count() == 0


def test_update_rejects_empty_null_and_owner_fields():
    user_id = create_user("user-a")
    create_subscription(user_id, "sub-a")
    headers = access_headers("user-a")

    assert client.put("/subscriptions/sub-a", headers=headers, json={}).status_code == 422
    assert client.put(
        "/subscriptions/sub-a", headers=headers, json={"serviceName": None}
    ).status_code == 422
    assert client.put(
        "/subscriptions/sub-a", headers=headers, json={"user_id": "other-user"}
    ).status_code == 422

    with TestSessionLocal() as db:
        persisted = db.query(SubscriptionDB).filter_by(id="sub-a").one()
        assert persisted.user_id == user_id
        assert persisted.serviceName == "Video Plan"


def test_admin_can_explicitly_access_other_users_subscriptions():
    create_user("admin", "ADMIN")
    user_b_id = create_user("user-b")
    create_subscription(user_b_id, "sub-b", "User B Plan")
    headers = access_headers("admin", "ADMIN")

    assert [item["id"] for item in client.get("/subscriptions", headers=headers).json()] == ["sub-b"]
    assert client.get("/subscriptions/sub-b", headers=headers).status_code == 200
    updated = client.put(
        "/subscriptions/sub-b", headers=headers, json={"serviceName": "Admin Updated"}
    )
    assert updated.status_code == 200
    assert client.delete("/subscriptions/sub-b", headers=headers).status_code == 204


@pytest.mark.parametrize("operation", ["create", "update", "delete"])
def test_database_commit_failure_rolls_back_changes(monkeypatch, operation):
    user_id = create_user("user-a")
    if operation != "create":
        create_subscription(user_id, "sub-a")

    class CommitFailureSession:
        def __init__(self, db):
            self.db = db

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc_value, traceback):
            self.db.close()
            return False

        def commit(self):
            raise SQLAlchemyError("simulated commit failure")

        def rollback(self):
            return self.db.rollback()

        def __getattr__(self, name):
            return getattr(self.db, name)

    monkeypatch.setattr(
        main,
        "SessionLocal",
        lambda: CommitFailureSession(TestSessionLocal()),
    )
    headers = access_headers("user-a")

    if operation == "create":
        response = client.post("/subscriptions", headers=headers, json=VALID_SUBSCRIPTION)
        assert response.status_code == 500
        with TestSessionLocal() as db:
            assert db.query(SubscriptionDB).count() == 0
    elif operation == "update":
        response = client.put(
            "/subscriptions/sub-a", headers=headers, json={"serviceName": "Uncommitted"}
        )
        assert response.status_code == 500
        with TestSessionLocal() as db:
            assert db.query(SubscriptionDB).filter_by(id="sub-a").one().serviceName == "Video Plan"
    else:
        response = client.delete("/subscriptions/sub-a", headers=headers)
        assert response.status_code == 500
        with TestSessionLocal() as db:
            assert db.query(SubscriptionDB).filter_by(id="sub-a").one().serviceName == "Video Plan"
