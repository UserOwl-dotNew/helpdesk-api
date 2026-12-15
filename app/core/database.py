from collections.abc import Iterator
from typing import Annotated

import psycopg
from fastapi import Depends
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import DATABASE_URL


class DatabaseConfigurationError(RuntimeError):
    pass


class Base(DeclarativeBase):
    pass


def connect():
    if not DATABASE_URL or not DATABASE_URL.strip():
        raise DatabaseConfigurationError("DATABASE_URL is not configured")

    return psycopg.connect(DATABASE_URL, connect_timeout=3)


engine = create_engine(
    "postgresql+psycopg://", creator=connect, pool_pre_ping=True, hide_parameters=True
)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)


def get_db() -> Iterator[Session]:
    with SessionLocal() as session:
        try:
            yield session
        except Exception:
            session.rollback()
            raise


DbSession = Annotated[Session, Depends(get_db)]
