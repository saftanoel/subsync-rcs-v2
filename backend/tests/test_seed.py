"""The demo seed is repeatable, synthetic and refuses production."""

import pytest
from fastapi.testclient import TestClient

import database
import main
import seed
from models_db import PaymentDB, SubscriptionDB, UserDB
from settings import settings

client = TestClient(main.app)


def counts():
    with database.SessionLocal() as db:
        return (
            db.query(UserDB).count(),
            db.query(SubscriptionDB).count(),
            db.query(PaymentDB).count(),
        )


def test_seed_is_idempotent():
    seed.seed()
    first = counts()
    seed.seed()
    assert counts() == first
    assert first == (
        len(seed.DEMO_USERS),
        len(seed.DEMO_SUBSCRIPTIONS),
        len(seed.DEMO_SUBSCRIPTIONS) * seed.PAYMENTS_PER_SUBSCRIPTION,
    )


def test_seeded_users_can_log_in_and_see_only_their_data():
    seed.seed()
    for spec in seed.DEMO_USERS:
        response = client.post(
            "/auth/login",
            data={"username": spec["username"], "password": seed.DEMO_PASSWORD},
        )
        assert response.status_code == 200
        token = response.json()["access_token"]
        listed = client.get(
            "/subscriptions?limit=100", headers={"Authorization": f"Bearer {token}"}
        )
        assert listed.status_code == 200
        expected = (
            len(seed.DEMO_SUBSCRIPTIONS)
            if spec["role"] == "ADMIN"
            else sum(1 for row in seed.DEMO_SUBSCRIPTIONS if row[0] == spec["username"])
        )
        assert len(listed.json()) == expected


def test_seed_uses_reserved_example_domains_only():
    assert all(user["email"].endswith("@example.invalid") for user in seed.DEMO_USERS)


def test_seed_refuses_production(monkeypatch):
    monkeypatch.setattr(settings, "app_env", "production")
    with pytest.raises(SystemExit):
        seed.seed()
    assert counts() == (0, 0, 0)
