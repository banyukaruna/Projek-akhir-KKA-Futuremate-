"""Database engine and session management."""

from __future__ import annotations

import threading
from contextlib import contextmanager
from typing import Generator, Optional

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from web.config import get_database_kind, get_database_url, is_production


class Base(DeclarativeBase):
    """Declarative base shared by all persistence models."""


_engine: Optional[Engine] = None
_session_factory: Optional[sessionmaker[Session]] = None
_engine_lock = threading.Lock()


def configure_engine(engine: Optional[Engine]) -> None:
    """Replace the cached engine; intended for isolated tests and tooling."""
    global _engine, _session_factory
    with _engine_lock:
        if _engine is not None and _engine is not engine:
            _engine.dispose()
        _engine = engine
        _session_factory = (
            sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
            if engine is not None
            else None
        )


def get_engine() -> Engine:
    """Get the shared SQLAlchemy engine, creating it on first use."""
    global _engine, _session_factory
    if _engine is not None:
        return _engine

    with _engine_lock:
        if _engine is not None:
            return _engine

        database_url = get_database_url()
        if not database_url:
            raise RuntimeError(
                "DATABASE_URL atau Streamlit secrets [database].url wajib diatur. "
                "Gunakan URL SQLite eksplisit hanya untuk pengembangan lokal."
            )

        database_kind = get_database_kind()
        if is_production() and database_kind != "postgresql":
            raise RuntimeError(
                "Lingkungan produksi wajib menggunakan DATABASE_URL PostgreSQL."
            )

        connect_args = (
            {"sslmode": "require"} if database_kind == "postgresql" else {}
        )
        _engine = create_engine(
            database_url,
            connect_args=connect_args,
            pool_pre_ping=True,
        )

        _session_factory = sessionmaker(
            bind=_engine, autoflush=False, expire_on_commit=False
        )
        return _engine


def get_session_factory() -> sessionmaker[Session]:
    """Return the configured session factory."""
    get_engine()
    assert _session_factory is not None
    return _session_factory


@contextmanager
def session_scope() -> Generator[Session, None, None]:
    """Commit a successful unit of work and roll back failed operations."""
    session = get_session_factory()()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
