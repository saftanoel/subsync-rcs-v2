# server side data validation
from fastapi import FastAPI, HTTPException, Query, WebSocket, WebSocketDisconnect, Depends, WebSocketException, status
from fastapi.middleware.cors import CORSMiddleware
from jwt.exceptions import InvalidTokenError
from typing import List, Optional
from uuid import uuid4
import asyncio
import math
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError

from models import Subscription, SubscriptionCreate, SubscriptionUpdate
from database import SessionLocal, init_db
from settings import settings
from models_db import SubscriptionDB, UserDB
from services import manager, generate_fake_data
import services
from strawberry.fastapi import GraphQLRouter
from schema import GraphQLContext, schema
from auth import (
    router as auth_router,
    get_current_user,
    get_admin_user,
    decode_access_token,
)

app = FastAPI(
    title="SubSync API",
    description="SubSync subscription and recurring-expense API (REST, GraphQL and WebSocket live updates).",
    version="3.1.0",
)

init_db()


def _sanitize_validation_value(value):
    if isinstance(value, float) and not math.isfinite(value):
        return str(value)
    if isinstance(value, dict):
        return {key: _sanitize_validation_value(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_sanitize_validation_value(item) for item in value]
    return value


@app.exception_handler(RequestValidationError)
async def request_validation_exception_handler(_request, exc: RequestValidationError):
    # Pydantic can include NaN/Infinity inputs in validation errors, which JSON forbids.
    errors = _sanitize_validation_value(exc.errors())
    return JSONResponse(status_code=422, content={"detail": jsonable_encoder(errors)})

app.include_router(auth_router, prefix="/auth")

# Middleware pentru CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# websockets and generator endpoints
@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket, token: str = Query(...)):
    try:
        decode_access_token(token)
    except InvalidTokenError:
        raise WebSocketException(code=status.WS_1008_POLICY_VIOLATION)

    await manager.connect(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket)


def _require_generator_enabled() -> None:
    # The synthetic data generator is a development aid and is off by default.
    if not settings.enable_generator:
        raise HTTPException(status_code=404, detail="Not Found")


@app.get("/generator/status")
def generator_status(current_user: UserDB = Depends(get_admin_user)):
    return {"enabled": settings.enable_generator, "running": services.is_generating}


@app.post("/start-generator")
async def start_generator(current_user: UserDB = Depends(get_admin_user)):
    _require_generator_enabled()
    if services.is_generating:
        return {"message": "Generator is already running"}
    services.is_generating = True
    asyncio.create_task(generate_fake_data())
    return "Generator started successfully"


@app.post("/stop-generator")
async def stop_generator(current_user: UserDB = Depends(get_admin_user)):
    _require_generator_enabled()
    if not services.is_generating:
        return {"message": "Generator is not running"}
    services.is_generating = False
    return "Generator stopped successfully"


# Subscription REST endpoints use the authenticated user's ownership scope.
def _subscription_query(db, current_user: UserDB):
    query = db.query(SubscriptionDB)
    if current_user.role and current_user.role.name == "ADMIN":
        return query
    return query.filter(SubscriptionDB.user_id == current_user.id)


@app.get("/subscriptions", response_model=List[Subscription])
def get_all_subscriptions(
    skip: int = Query(0, ge=0), limit: int = Query(10, ge=1, le=100),
    current_user: UserDB = Depends(get_current_user)
):
    with SessionLocal() as db:
        subs: List[SubscriptionDB] = _subscription_query(db, current_user).offset(skip).limit(limit).all()
        return [Subscription.model_validate(sub) for sub in subs]


@app.get("/subscriptions/{sub_id}", response_model=Subscription)
def get_subscription(sub_id: str, current_user: UserDB = Depends(get_current_user)):
    with SessionLocal() as db:
        sub: Optional[SubscriptionDB] = _subscription_query(db, current_user).filter(
            SubscriptionDB.id == sub_id
        ).first()
        if not sub:
            raise HTTPException(status_code=404, detail="Subscription not found")
        return Subscription.model_validate(sub)


@app.post("/subscriptions", response_model=Subscription, status_code=201)
def create_subscription(sub_in: SubscriptionCreate, current_user: UserDB = Depends(get_current_user)):
    with SessionLocal() as db:
        new_sub = SubscriptionDB(id=str(uuid4()), user_id=current_user.id, **sub_in.model_dump())
        try:
            db.add(new_sub)
            db.flush()
            db.refresh(new_sub)
            response_sub = Subscription.model_validate(new_sub)
            db.commit()
        except SQLAlchemyError as exc:
            db.rollback()
            raise HTTPException(
                status_code=500, detail="Unable to create subscription"
            ) from exc
        except Exception:
            db.rollback()
            raise
        return response_sub


@app.put("/subscriptions/{sub_id}", response_model=Subscription)
def update_subscription(sub_id: str, sub_in: SubscriptionUpdate, current_user: UserDB = Depends(get_current_user)):
    with SessionLocal() as db:
        sub: Optional[SubscriptionDB] = _subscription_query(db, current_user).filter(
            SubscriptionDB.id == sub_id
        ).first()
        if not sub:
            raise HTTPException(status_code=404, detail="Subscription not found")

        update_data = sub_in.model_dump(exclude_unset=True)
        for key, value in update_data.items():
            setattr(sub, key, value)

        try:
            db.flush()
            db.refresh(sub)
            response_sub = Subscription.model_validate(sub)
            db.commit()
        except SQLAlchemyError as exc:
            db.rollback()
            raise HTTPException(
                status_code=500, detail="Unable to update subscription"
            ) from exc
        except Exception:
            db.rollback()
            raise
        return response_sub


@app.delete("/subscriptions/{sub_id}", status_code=204)
def delete_subscription(sub_id: str, current_user: UserDB = Depends(get_current_user)):
    with SessionLocal() as db:
        sub = _subscription_query(db, current_user).filter(
            SubscriptionDB.id == sub_id
        ).first()
        if not sub:
            raise HTTPException(status_code=404, detail="Subscription not found")

        try:
            db.delete(sub)
            db.commit()
        except SQLAlchemyError as exc:
            db.rollback()
            raise HTTPException(
                status_code=500, detail="Unable to delete subscription"
            ) from exc



# graphql endpoint: uses the same access-token and database-user validation as REST.
def get_graphql_context(
    current_user: UserDB = Depends(get_current_user),
) -> GraphQLContext:
    role_name = str(current_user.role.name) if current_user.role else None
    return GraphQLContext(user_id=str(current_user.id), role_name=role_name)


graphql_app = GraphQLRouter(schema, context_getter=get_graphql_context)
app.include_router(graphql_app, prefix="/graphql")
