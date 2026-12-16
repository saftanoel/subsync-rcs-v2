"""Seed the local development database with synthetic demo data.

Run from the repository root (loads backend/.env, which must set SECRET_KEY):

    scripts/dev-backend.sh --seed-only

* Uses the configured DATABASE_URL (default backend/var/subsync_dev.db).
* Idempotent: running it again does not duplicate users, subscriptions or payments.
* Refuses to run when APP_ENV=production.
* All users, e-mail addresses and services are fictional. The demo passwords
  are for local development only and are documented in the README.
"""

import sys
import uuid
from datetime import date, timedelta

from settings import settings

DEMO_PASSWORD = "subsync-demo"
_NAMESPACE = uuid.UUID("6f1d0c1e-6a55-4c39-9a0e-5b7f5a1e0d42")

DEMO_USERS = [
    {"username": "demo_user", "email": "demo_user@example.invalid", "role": "USER"},
    {"username": "demo_user2", "email": "demo_user2@example.invalid", "role": "USER"},
    {"username": "demo_admin", "email": "demo_admin@example.invalid", "role": "ADMIN"},
]

# (owner, service, category, monthly cost, billing cycle, next payment, rating)
DEMO_SUBSCRIPTIONS = [
    ("demo_user", "StreamBox Plus", "Entertainment", 12.99, "Monthly", "2027-01-05", 4),
    ("demo_user", "TuneWave Family", "Music", 16.99, "Monthly", "2027-01-12", 5),
    ("demo_user", "CloudVault 2TB", "Cloud Storage", 9.99, "Monthly", "2027-01-18", 4),
    ("demo_user", "CodeForge Pro", "Software", 20.00, "Monthly", "2027-01-21", 5),
    ("demo_user", "FitTrack Gym", "Fitness", 39.00, "Monthly", "2027-01-01", 3),
    ("demo_user", "DailyLedger News", "News", 4.50, "Weekly", "2026-12-22", 2),
    ("demo_user", "PixelArena Pass", "Entertainment", 14.99, "Monthly", "2027-01-09", 4),
    ("demo_user", "NoteNest Premium", "Productivity", 5.00, "Annual", "2027-06-30", 4),
    ("demo_user", "LinguaLoop", "Education", 7.99, "Monthly", "2027-01-15", 3),
    ("demo_user2", "StreamBox Basic", "Entertainment", 7.99, "Monthly", "2027-01-08", 3),
    ("demo_user2", "PhotoFrame Cloud", "Cloud Storage", 2.99, "Monthly", "2027-01-11", 4),
    ("demo_user2", "TaskPilot Teams", "Productivity", 8.00, "Monthly", "2027-01-25", 5),
    ("demo_user2", "Yoga Daily", "Fitness", 10.00, "Monthly", "2027-01-03", 4),
    ("demo_admin", "OpsBoard", "Software", 25.00, "Monthly", "2027-01-20", 4),
    ("demo_admin", "Weekly Digest", "News", 3.00, "Weekly", "2026-12-23", 3),
]

PAYMENTS_PER_SUBSCRIPTION = 3


def _stable_id(*parts: str) -> str:
    return str(uuid.uuid5(_NAMESPACE, ":".join(parts)))


def _previous_due_dates(next_payment: str, cycle: str, count: int):
    due = date.fromisoformat(next_payment)
    step = {"Weekly": timedelta(weeks=1), "Monthly": timedelta(days=30), "Annual": timedelta(days=365)}[cycle]
    return [(due - step * i).isoformat() for i in range(1, count + 1)]


def seed() -> None:
    if settings.is_production:
        raise SystemExit("Refusing to seed: APP_ENV is 'production'.")

    from auth import get_or_create_role, get_password_hash
    from database import SessionLocal, init_db
    from models_db import PaymentDB, SubscriptionDB, UserDB

    init_db()
    created = {"users": 0, "subscriptions": 0, "payments": 0}

    with SessionLocal() as db:
        users = {}
        for spec in DEMO_USERS:
            role = get_or_create_role(db, spec["role"])
            user = db.query(UserDB).filter_by(username=spec["username"]).first()
            if user is None:
                user = UserDB(
                    id=_stable_id("user", spec["username"]),
                    username=spec["username"],
                    email=spec["email"],
                    hashed_password=get_password_hash(DEMO_PASSWORD),
                    role_id=role.id,
                )
                db.add(user)
                created["users"] += 1
            users[spec["username"]] = user
        db.flush()

        for owner, service, category, cost, cycle, next_payment, rating in DEMO_SUBSCRIPTIONS:
            sub_id = _stable_id("subscription", owner, service)
            if db.get(SubscriptionDB, sub_id) is None:
                db.add(
                    SubscriptionDB(
                        id=sub_id,
                        user_id=users[owner].id,
                        serviceName=service,
                        category=category,
                        monthlyCost=cost,
                        billingCycle=cycle,
                        nextPayment=next_payment,
                        valueRating=rating,
                    )
                )
                created["subscriptions"] += 1
                db.flush()
            for paid_on in _previous_due_dates(next_payment, cycle, PAYMENTS_PER_SUBSCRIPTION):
                payment_id = _stable_id("payment", sub_id, paid_on)
                if db.get(PaymentDB, payment_id) is None:
                    db.add(PaymentDB(id=payment_id, amount=cost, date=paid_on, subscription_id=sub_id))
                    created["payments"] += 1

        db.commit()

    print(
        "Seed complete: "
        f"{created['users']} users, {created['subscriptions']} subscriptions, "
        f"{created['payments']} payments created ({settings.database_url})."
    )


if __name__ == "__main__":
    try:
        seed()
    except RuntimeError as exc:
        print(f"Seed failed: {exc}", file=sys.stderr)
        sys.exit(1)
