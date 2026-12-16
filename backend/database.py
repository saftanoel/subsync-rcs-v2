from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from sqlalchemy.pool import StaticPool

from settings import is_in_memory_sqlite, prepare_database_location, settings

SQLALCHEMY_DATABASE_URL = settings.database_url

_engine_kwargs = {}
if SQLALCHEMY_DATABASE_URL.startswith("sqlite"):
    _engine_kwargs["connect_args"] = {"check_same_thread": False}
    if is_in_memory_sqlite(SQLALCHEMY_DATABASE_URL):
        # One shared connection keeps an in-memory database alive across sessions.
        _engine_kwargs["poolclass"] = StaticPool

prepare_database_location(SQLALCHEMY_DATABASE_URL)
engine = create_engine(SQLALCHEMY_DATABASE_URL, **_engine_kwargs)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    pass


def init_db() -> None:
    """Create missing tables. Safe to call repeatedly."""
    import models_db  # noqa: F401  (registers the models on Base.metadata)

    Base.metadata.create_all(bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
