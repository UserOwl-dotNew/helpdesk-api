import psycopg
from psycopg.rows import dict_row

from app.core.config import DATABASE_URL


class DatabaseConfigurationError(RuntimeError):
    pass


def get_connection():
    if not DATABASE_URL:
        raise DatabaseConfigurationError("DATABASE_URL is not configured")

    return psycopg.connect(
        DATABASE_URL,
        row_factory=dict_row,
        connect_timeout=3
    )
