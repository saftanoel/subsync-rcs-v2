from typing import List, Optional
import uuid

import strawberry
from graphql import GraphQLError
from strawberry.fastapi import BaseContext
from strawberry.types import Info

from database import SessionLocal
from models_db import PaymentDB, SubscriptionDB


class GraphQLContext(BaseContext):
    """Identity established by the shared FastAPI authentication dependency."""

    def __init__(self, user_id: str, role_name: Optional[str]):
        super().__init__()
        self.user_id = user_id
        self.role_name = role_name


@strawberry.type
class PaymentNode:
    id: str
    amount: float
    date: str
    subscription_id: str


@strawberry.type
class SubscriptionNode:
    id: str
    serviceName: str
    category: str
    monthlyCost: float
    billingCycle: str
    nextPayment: str
    valueRating: int
    payments: List[PaymentNode]


def _is_admin(info: Info[GraphQLContext]) -> bool:
    return info.context.role_name == "ADMIN"


def _owned_subscriptions(query, info: Info[GraphQLContext]):
    if not _is_admin(info):
        query = query.filter(SubscriptionDB.user_id == info.context.user_id)
    return query


def _payment_node(payment: PaymentDB) -> PaymentNode:
    return PaymentNode(
        id=payment.id,
        amount=payment.amount,
        date=payment.date,
        subscription_id=payment.subscription_id,
    )


def _subscription_node(subscription: SubscriptionDB) -> SubscriptionNode:
    return SubscriptionNode(
        id=subscription.id,
        serviceName=subscription.serviceName,
        category=subscription.category,
        monthlyCost=subscription.monthlyCost,
        billingCycle=subscription.billingCycle,
        nextPayment=subscription.nextPayment,
        valueRating=subscription.valueRating,
        payments=[_payment_node(payment) for payment in subscription.payments],
    )


@strawberry.type
class Query:
    @strawberry.field
    def all_subscriptions(
        self,
        info: Info[GraphQLContext],
        skip: int = 0,
        limit: int = 10,
    ) -> List[SubscriptionNode]:
        with SessionLocal() as db:
            query = _owned_subscriptions(db.query(SubscriptionDB), info)
            subscriptions = query.offset(skip).limit(limit).all()
            return [_subscription_node(subscription) for subscription in subscriptions]

    @strawberry.field
    def subscription_by_id(
        self, info: Info[GraphQLContext], sub_id: str
    ) -> Optional[SubscriptionNode]:
        with SessionLocal() as db:
            query = db.query(SubscriptionDB).filter(SubscriptionDB.id == sub_id)
            subscription = _owned_subscriptions(query, info).first()
            return _subscription_node(subscription) if subscription else None


@strawberry.type
class Mutation:
    @strawberry.mutation
    def add_subscription(
        self,
        info: Info[GraphQLContext],
        serviceName: str,
        category: str,
        monthlyCost: float,
        billingCycle: str,
        nextPayment: str,
        valueRating: int,
    ) -> SubscriptionNode:
        with SessionLocal() as db:
            subscription = SubscriptionDB(
                id=str(uuid.uuid4()),
                user_id=info.context.user_id,
                serviceName=serviceName,
                category=category,
                monthlyCost=monthlyCost,
                billingCycle=billingCycle,
                nextPayment=nextPayment,
                valueRating=valueRating,
            )
            db.add(subscription)
            db.commit()
            db.refresh(subscription)
            return _subscription_node(subscription)

    @strawberry.mutation
    def delete_subscription(self, info: Info[GraphQLContext], sub_id: str) -> bool:
        with SessionLocal() as db:
            query = db.query(SubscriptionDB).filter(SubscriptionDB.id == sub_id)
            subscription = _owned_subscriptions(query, info).first()
            if not subscription:
                return False
            db.delete(subscription)
            db.commit()
            return True

    @strawberry.mutation
    def add_payment(
        self,
        info: Info[GraphQLContext],
        subscription_id: str,
        amount: float,
        date: str,
    ) -> PaymentNode:
        with SessionLocal() as db:
            query = db.query(SubscriptionDB).filter(
                SubscriptionDB.id == subscription_id
            )
            subscription = _owned_subscriptions(query, info).first()
            if not subscription:
                raise GraphQLError(
                    "Subscription not found",
                    extensions={"code": "NOT_FOUND"},
                )

            payment = PaymentDB(
                id=str(uuid.uuid4()),
                amount=amount,
                date=date,
                subscription_id=subscription.id,
            )
            db.add(payment)
            db.commit()
            db.refresh(payment)
            return _payment_node(payment)

    @strawberry.mutation
    def delete_payment(
        self,
        info: Info[GraphQLContext],
        subscription_id: str,
        payment_id: str,
    ) -> bool:
        with SessionLocal() as db:
            subscription_query = db.query(SubscriptionDB).filter(
                SubscriptionDB.id == subscription_id
            )
            subscription = _owned_subscriptions(subscription_query, info).first()
            if not subscription:
                return False

            payment = (
                db.query(PaymentDB)
                .filter(
                    PaymentDB.id == payment_id,
                    PaymentDB.subscription_id == subscription.id,
                )
                .first()
            )
            if not payment:
                return False
            db.delete(payment)
            db.commit()
            return True


schema = strawberry.Schema(query=Query, mutation=Mutation)
