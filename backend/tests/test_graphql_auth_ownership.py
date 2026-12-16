"""GraphQL auth and ownership tests using the shared in-memory SQLite setup."""

from datetime import datetime, timedelta, timezone
from typing import Optional

import jwt
from fastapi.testclient import TestClient

import auth
import database
import main
from models_db import PaymentDB, SubscriptionDB
from tests.helpers import create_user

TestSessionLocal = database.SessionLocal
client = TestClient(main.app)


def create_subscription(
    subscription_id: str, user_id: str, service_name: str = "Test Service"
) -> None:
    with TestSessionLocal() as db:
        db.add(
            SubscriptionDB(
                id=subscription_id,
                serviceName=service_name,
                category="Media",
                monthlyCost=10.0,
                billingCycle="Monthly",
                nextPayment="2026-12-01",
                valueRating=4,
                user_id=user_id,
            )
        )
        db.commit()


def create_payment(payment_id: str, subscription_id: str) -> None:
    with TestSessionLocal() as db:
        db.add(
            PaymentDB(
                id=payment_id,
                amount=10.0,
                date="2026-11-01",
                subscription_id=subscription_id,
            )
        )
        db.commit()


def make_token(username: str, role_name: str = "USER") -> str:
    return auth.create_access_token({"sub": username, "role": role_name})


def graphql_request(
    query: str, token: Optional[str] = None, variables: Optional[dict] = None
):
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    return client.post(
        "/graphql",
        headers=headers,
        json={"query": query, "variables": variables or {}},
    )


def test_anonymous_graphql_query_is_rejected():
    response = graphql_request("query { allSubscriptions { id } }")
    assert response.status_code == 401


def test_token_with_other_purpose_cannot_access_graphql():
    create_user("user-a")
    other_purpose = jwt.encode(
        {
            "sub": "user-a",
            "token_use": "not-access",
            "exp": datetime.now(timezone.utc) + timedelta(minutes=5),
        },
        auth.SECRET_KEY,
        algorithm=auth.ALGORITHM,
    )
    response = graphql_request("query { allSubscriptions { id } }", other_purpose)
    assert response.status_code == 401


def test_expired_access_token_cannot_access_graphql():
    create_user("user-a")
    expired_token = auth.create_access_token(
        {"sub": "user-a"}, expires_delta=timedelta(seconds=-1)
    )
    response = graphql_request("query { allSubscriptions { id } }", expired_token)
    assert response.status_code == 401


def test_valid_user_only_lists_and_retrieves_owned_subscriptions_with_payments():
    user_a_id = create_user("user-a")
    user_b_id = create_user("user-b")
    create_subscription("sub-a", user_a_id, "A Plan")
    create_subscription("sub-b", user_b_id, "B Plan")
    create_payment("payment-a", "sub-a")
    create_payment("payment-b", "sub-b")

    response = graphql_request(
        """
        query {
          allSubscriptions { id serviceName payments { id amount } }
          subscriptionById(subId: "sub-a") { id payments { id } }
        }
        """,
        make_token("user-a"),
    )

    assert response.status_code == 200
    data = response.json()["data"]
    assert [item["id"] for item in data["allSubscriptions"]] == ["sub-a"]
    assert [item["id"] for item in data["allSubscriptions"][0]["payments"]] == [
        "payment-a"
    ]
    assert data["subscriptionById"]["id"] == "sub-a"
    assert data["subscriptionById"]["payments"][0]["id"] == "payment-a"


def test_user_cannot_retrieve_update_or_delete_another_users_subscription():
    user_a_id = create_user("user-a")
    user_b_id = create_user("user-b")
    create_subscription("sub-b", user_b_id, "B Plan")
    token = make_token("user-a")

    retrieve = graphql_request(
        'query { subscriptionById(subId: "sub-b") { id } }', token
    )
    delete = graphql_request(
        'mutation { deleteSubscription(subId: "sub-b") }', token
    )
    update = client.put(
        "/subscriptions/sub-b",
        headers={"Authorization": f"Bearer {token}"},
        json={"serviceName": "Changed by A"},
    )

    assert retrieve.status_code == 200
    assert retrieve.json()["data"]["subscriptionById"] is None
    assert delete.status_code == 200
    assert delete.json()["data"]["deleteSubscription"] is False
    assert update.status_code == 404
    with TestSessionLocal() as db:
        subscription = db.query(SubscriptionDB).filter_by(id="sub-b").one()
        assert subscription.user_id == user_b_id
        assert subscription.serviceName == "B Plan"


def test_user_cannot_access_or_create_payments_for_another_users_subscription():
    user_a_id = create_user("user-a")
    user_b_id = create_user("user-b")
    create_subscription("sub-a", user_a_id, "A Plan")
    create_subscription("sub-b", user_b_id, "B Plan")
    create_payment("payment-b", "sub-b")
    token = make_token("user-a")

    hidden_payment = graphql_request(
        'query { subscriptionById(subId: "sub-b") { payments { id } } }', token
    )
    add_payment = graphql_request(
        """
        mutation Add($subscriptionId: String!, $amount: Float!, $date: String!) {
          addPayment(subscriptionId: $subscriptionId, amount: $amount, date: $date) { id }
        }
        """,
        token,
        {"subscriptionId": "sub-b", "amount": 22.0, "date": "2026-11-09"},
    )
    delete_payment = graphql_request(
        """
        mutation Delete($subscriptionId: String!, $paymentId: String!) {
          deletePayment(subscriptionId: $subscriptionId, paymentId: $paymentId)
        }
        """,
        token,
        {"subscriptionId": "sub-b", "paymentId": "payment-b"},
    )

    assert hidden_payment.status_code == 200
    assert hidden_payment.json()["data"]["subscriptionById"] is None
    assert add_payment.status_code == 200
    assert "errors" in add_payment.json()
    assert delete_payment.status_code == 200
    assert delete_payment.json()["data"]["deletePayment"] is False
    with TestSessionLocal() as db:
        payments = db.query(PaymentDB).filter_by(subscription_id="sub-b").all()
        assert [payment.id for payment in payments] == ["payment-b"]


def test_subscription_creation_assigns_authenticated_owner_and_rejects_client_owner():
    user_a_id = create_user("user-a")
    user_b_id = create_user("user-b")
    token = make_token("user-a")
    with_client_owner = graphql_request(
        """
        mutation {
          addSubscription(
            serviceName: "Forged Owner", category: "Media", monthlyCost: 10,
            billingCycle: "Monthly", nextPayment: "2026-12-01", valueRating: 4,
            userId: "user-b"
          ) { id }
        }
        """,
        token,
    )
    assert "errors" in with_client_owner.json()

    create_response = graphql_request(
        """
        mutation Create($serviceName: String!) {
          addSubscription(
            serviceName: $serviceName, category: "Media", monthlyCost: 10,
            billingCycle: "Monthly", nextPayment: "2026-12-01", valueRating: 4
          ) { id serviceName }
        }
        """,
        token,
        {"serviceName": "A Plan"},
    )
    assert create_response.status_code == 200
    assert create_response.json()["data"]["addSubscription"]["serviceName"] == "A Plan"
    created_id = create_response.json()["data"]["addSubscription"]["id"]
    with TestSessionLocal() as db:
        created = db.query(SubscriptionDB).filter_by(id=created_id).one()
        assert created.user_id == user_a_id
        assert created.user_id != user_b_id


def test_authenticated_payment_operations_for_owned_subscription_still_work():
    user_id = create_user("user-a")
    create_subscription("sub-a", user_id)
    token = make_token("user-a")

    added = graphql_request(
        """
        mutation Add($subscriptionId: String!, $amount: Float!, $date: String!) {
          addPayment(subscriptionId: $subscriptionId, amount: $amount, date: $date) {
            id amount date subscriptionId
          }
        }
        """,
        token,
        {"subscriptionId": "sub-a", "amount": 12.5, "date": "2026-11-09"},
    )
    assert added.status_code == 200
    payment_id = added.json()["data"]["addPayment"]["id"]

    deleted = graphql_request(
        """
        mutation Delete($subscriptionId: String!, $paymentId: String!) {
          deletePayment(subscriptionId: $subscriptionId, paymentId: $paymentId)
        }
        """,
        token,
        {"subscriptionId": "sub-a", "paymentId": payment_id},
    )
    assert deleted.status_code == 200
    assert deleted.json()["data"]["deletePayment"] is True


def test_admin_role_explicitly_retains_broader_subscription_read_access():
    create_user("admin-user", role_name="ADMIN")
    user_b_id = create_user("user-b")
    create_subscription("sub-b", user_b_id, "B Plan")

    response = graphql_request(
        "query { allSubscriptions { id } }", make_token("admin-user", "ADMIN")
    )

    assert response.status_code == 200
    assert [item["id"] for item in response.json()["data"]["allSubscriptions"]] == [
        "sub-b"
    ]
