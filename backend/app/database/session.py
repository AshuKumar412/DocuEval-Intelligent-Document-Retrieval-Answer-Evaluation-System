"""SQLAlchemy database engine, session management, and initialization."""

from typing import Generator
from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import declarative_base, sessionmaker, Session

from app.core.config import get_settings

Base = declarative_base()

_engine = None
_SessionLocal = None


def get_engine(db_url: str | None = None):
    global _engine
    if db_url is not None:
        engine = create_engine(
            db_url,
            connect_args={"check_same_thread": False} if db_url.startswith("sqlite") else {},
            pool_pre_ping=True,
        )
        if db_url.startswith("sqlite"):
            @event.listens_for(engine, "connect")
            def set_sqlite_pragma(dbapi_connection, connection_record):
                cursor = dbapi_connection.cursor()
                cursor.execute("PRAGMA foreign_keys=ON")
                cursor.execute("PRAGMA journal_mode=WAL")
                cursor.close()
        return engine

    if _engine is None:
        settings = get_settings()
        settings.ensure_directories()
        url = f"sqlite:///{settings.sqlite_path}"
        _engine = create_engine(
            url,
            connect_args={"check_same_thread": False},
            pool_pre_ping=True,
        )

        @event.listens_for(_engine, "connect")
        def set_sqlite_pragma(dbapi_connection, connection_record):
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.execute("PRAGMA journal_mode=WAL")
            cursor.close()

    return _engine


def get_session_factory():
    global _SessionLocal
    if _SessionLocal is None:
        _SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=get_engine())
    return _SessionLocal


def get_db() -> Generator[Session, None, None]:
    SessionLocal = get_session_factory()
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db(engine=None) -> None:
    from app.models import db_models  # noqa: F401
    target_engine = engine or get_engine()
    Base.metadata.create_all(bind=target_engine)

    # Non-destructive schema migration: add user_id column to existing tables if upgrading
    tables_needing_user_id = (
        "documents",
        "chat_sessions",
        "evaluation_datasets",
        "evaluation_runs",
        "benchmark_runs",
    )
    with target_engine.begin() as conn:
        for tbl in tables_needing_user_id:
            cols = [row[1] for row in conn.execute(text(f"PRAGMA table_info({tbl})")).fetchall()]
            if "user_id" not in cols:
                conn.execute(text(f"ALTER TABLE {tbl} ADD COLUMN user_id VARCHAR(36)"))
