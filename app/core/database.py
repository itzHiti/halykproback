"""SQLAlchemy engine / session wiring.

The engine is created lazily so tests can point ``DATABASE_URL`` at a throwaway
SQLite file and call :func:`reset_engine` between cases.
"""

from __future__ import annotations

import json
from collections.abc import Generator
from datetime import datetime
from typing import Any

from sqlalchemy import create_engine, inspect
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker
from sqlalchemy.schema import Column

from app.core.config import get_settings


class Base(DeclarativeBase):
    """Declarative base shared by every ORM model."""


_engine: Any | None = None
_session_factory: sessionmaker[Session] | None = None


def get_engine() -> Any:
    global _engine
    if _engine is None:
        settings = get_settings()
        connect_args = (
            {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}
        )
        _engine = create_engine(settings.database_url, connect_args=connect_args, future=True)
    return _engine


def get_session_factory() -> sessionmaker[Session]:
    global _session_factory
    if _session_factory is None:
        _session_factory = sessionmaker(
            bind=get_engine(),
            autoflush=False,
            expire_on_commit=False,
        )
    return _session_factory


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency that yields a request-scoped session."""
    db = get_session_factory()()
    try:
        yield db
    finally:
        db.close()


def _default_literal(column: Column[Any]) -> str | None:
    """Render a column's Python-side default as a SQL literal for ALTER ... ADD COLUMN.

    Supports the scalar/callable defaults this project uses (strings, ints, bools,
    and ``list`` for JSON columns). Returns ``None`` when no safe literal exists.
    """
    default = column.default
    if default is None:
        return None
    arg = getattr(default, "arg", None)
    if arg is None:
        return None
    try:
        value = arg() if getattr(default, "is_callable", False) else arg
    except Exception:  # noqa: BLE001
        return None
    if isinstance(value, datetime):
        return None
    if isinstance(value, bool):
        return "1" if value else "0"
    if isinstance(value, (int, float)):
        return str(value)
    if isinstance(value, (list, dict)):
        return "'" + json.dumps(value).replace("'", "''") + "'"
    if isinstance(value, str):
        return "'" + value.replace("'", "''") + "'"
    return None


def _ensure_columns(engine: Any) -> None:
    """Additive auto-migration for SQLite: add any model columns missing from an
    existing table (handles schema drift from earlier versions without data loss).
    All schema changes in this project are additive, so this fully reconciles."""
    if not engine.url.get_backend_name().startswith("sqlite"):
        return
    inspector = inspect(engine)
    existing_tables = set(inspector.get_table_names())
    with engine.begin() as conn:
        for table in Base.metadata.sorted_tables:
            if table.name not in existing_tables:
                continue
            present = {col["name"] for col in inspector.get_columns(table.name)}
            for column in table.columns:
                if column.name in present:
                    continue
                ddl_type = column.type.compile(engine.dialect)
                literal = _default_literal(column)
                clause = f" DEFAULT {literal}" if literal is not None else ""
                not_null = " NOT NULL" if not column.nullable and literal is not None else ""
                conn.exec_driver_sql(
                    f'ALTER TABLE "{table.name}" '
                    f'ADD COLUMN "{column.name}" {ddl_type}{clause}{not_null}'
                )


def init_db() -> None:
    """Create tables, reconcile columns, and seed. Called on application startup."""
    from app import models  # noqa: F401  (registers mappers)
    from app.seed import seed_database

    engine = get_engine()
    Base.metadata.create_all(bind=engine)
    _ensure_columns(engine)
    with get_session_factory()() as db:
        seed_database(db)


def reset_engine() -> None:
    """Drop cached engine/session/settings — used by the test fixture."""
    global _engine, _session_factory
    get_settings.cache_clear()
    if _engine is not None:
        _engine.dispose()
    _engine = None
    _session_factory = None
