"""SQLAlchemy engine, Base metadata, and session factory.

PostgreSQL-first by default via DATABASE_URL. SQLite URLs are supported
explicitly for isolated automated tests (never silently substituted).
"""

from collections.abc import Generator
from functools import lru_cache
from typing import Any

from sqlalchemy import Engine, create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import get_settings


class Base(DeclarativeBase):
    """Shared declarative base class for all SQLAlchemy ORM models."""


def _build_engine_kwargs(database_url: str) -> dict[str, Any]:
    if database_url.startswith("sqlite"):
        return {
            "connect_args": {"check_same_thread": False, "timeout": 30},
            "future": True,
        }
    return {
        "pool_pre_ping": True,
        "pool_size": 10,
        "max_overflow": 20,
        "pool_recycle": 1800,
        "future": True,
    }


def create_db_engine(database_url: str) -> Engine:
    """Create a configured SQLAlchemy engine for PostgreSQL (or SQLite tests)."""
    engine = create_engine(database_url, **_build_engine_kwargs(database_url))
    if database_url.startswith("sqlite"):
        @event.listens_for(engine, "connect")
        def _set_sqlite_pragma(dbapi_connection: Any, _connection_record: Any) -> None:
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()
    return engine


@lru_cache
def get_engine() -> Engine:
    """Create and cache the primary SQLAlchemy engine using DATABASE_URL."""
    settings = get_settings()
    return create_db_engine(settings.database_url)


@lru_cache
def get_session_factory() -> sessionmaker[Session]:
    """Return a cached session factory bound to the configured engine."""
    return sessionmaker(autocommit=False, autoflush=False, bind=get_engine(), future=True)


def reset_db_caches() -> None:
    """Clear cached engine/session factories (used by test fixtures)."""
    get_session_factory.cache_clear()
    get_engine.cache_clear()


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency that provides a scoped database session."""
    db = get_session_factory()()
    try:
        yield db
    finally:
        db.close()
