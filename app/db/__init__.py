from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.engine import URL, make_url
from sqlalchemy.exc import ArgumentError
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import DATABASE_URL


class DatabaseConfigurationError(RuntimeError):
    pass


def postgres_url(value: str | None) -> URL:
    if not value:
        raise DatabaseConfigurationError("DATABASE_URL is not configured")
    try:
        url = make_url(value)
    except (ArgumentError, ValueError):
        raise DatabaseConfigurationError("Invalid DATABASE_URL") from None
    if url.drivername not in {"postgresql", "postgresql+psycopg", "postgres"}:
        raise DatabaseConfigurationError("Expected PostgreSQL DATABASE_URL")
    return url.set(drivername="postgresql+psycopg")


class Base(DeclarativeBase):
    pass


# Engine is lazy: no network connection is opened at import time.
engine = None
configuration_error = None
try:
    engine = create_engine(
        postgres_url(DATABASE_URL),
        pool_pre_ping=True,
        connect_args={"connect_timeout": 3},
        hide_parameters=True,
    )
except DatabaseConfigurationError as exc:
    configuration_error = exc

SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_db() -> Iterator[Session]:
    if configuration_error is not None:
        raise configuration_error
    with SessionLocal() as db:
        try:
            yield db
        except Exception:
            db.rollback()
            raise
        # Session.__exit__ closes the session and releases its connection.
