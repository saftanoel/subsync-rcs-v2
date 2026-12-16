"""Ordinary application authentication: registration, password login, JWT access tokens.

The RCS baseline keeps only standard username/password login with hashed
passwords, expiring access tokens and USER/ADMIN roles.
"""

import typing
import uuid
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from jwt.exceptions import InvalidTokenError
from passlib.context import CryptContext
from sqlalchemy.orm import Session

from database import get_db
from models_db import RoleDB, UserDB
from schemas import Token, UserCreate, UserResponse
from settings import settings

SECRET_KEY = settings.require_secret_key()
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = settings.access_token_expire_minutes

# Every token this app issues is an access token; the claim lets the decoder
# reject tokens that were minted for any other purpose.
TOKEN_USE_ACCESS = "access"

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")
router = APIRouter(tags=["Auth"])


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)


def create_access_token(
    data: dict, expires_delta: typing.Optional[timedelta] = None
) -> str:
    to_encode = data.copy()
    to_encode.setdefault("token_use", TOKEN_USE_ACCESS)
    if to_encode["token_use"] != TOKEN_USE_ACCESS:
        raise ValueError("Only access tokens can be issued")
    expire = datetime.now(timezone.utc) + (
        expires_delta
        if expires_delta is not None
        else timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    to_encode["exp"] = expire
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def decode_access_token(token: str) -> dict:
    payload = jwt.decode(
        token,
        SECRET_KEY,
        algorithms=[ALGORITHM],
        options={"require": ["exp", "sub", "token_use"]},
    )
    if payload.get("token_use") != TOKEN_USE_ACCESS:
        raise InvalidTokenError("Incorrect token purpose")
    if not isinstance(payload.get("sub"), str) or not payload["sub"]:
        raise InvalidTokenError("Invalid token subject")
    return payload


def get_current_user(
    token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)
) -> UserDB:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        username = decode_access_token(token)["sub"]
    except InvalidTokenError:
        raise credentials_exception
    user = db.query(UserDB).filter(UserDB.username == username).first()
    if user is None:
        raise credentials_exception
    return user


def get_admin_user(current_user: UserDB = Depends(get_current_user)) -> UserDB:
    if not current_user.role or current_user.role.name != "ADMIN":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have enough permissions to access this resource",
        )
    return current_user


def get_or_create_role(db: Session, name: str) -> RoleDB:
    role = db.query(RoleDB).filter(RoleDB.name == name).first()
    if role is None:
        role = RoleDB(id=str(uuid.uuid4()), name=name)
        db.add(role)
        db.flush()
    return role


@router.post("/register", response_model=UserResponse)
def register(user_in: UserCreate, db: Session = Depends(get_db)):
    if db.query(UserDB).filter(UserDB.username == user_in.username).first():
        raise HTTPException(status_code=400, detail="Username already registered")
    if db.query(UserDB).filter(UserDB.email == user_in.email).first():
        raise HTTPException(status_code=400, detail="Email already registered")

    role = get_or_create_role(db, "USER")
    new_user = UserDB(
        id=str(uuid.uuid4()),
        username=user_in.username,
        email=user_in.email,
        hashed_password=get_password_hash(user_in.password),
        role_id=role.id,
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return UserResponse(
        id=str(new_user.id),
        username=str(new_user.username),
        email=str(new_user.email),
        role=str(role.name),
    )


@router.post("/login", response_model=Token)
def login(
    form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)
):
    user = db.query(UserDB).filter(UserDB.username == form_data.username).first()
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    role_name = str(user.role.name) if user.role else "USER"
    access_token = create_access_token(
        {"sub": str(user.username), "role": role_name, "token_use": TOKEN_USE_ACCESS}
    )
    return {"access_token": access_token, "token_type": "bearer"}
