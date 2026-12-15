import logging

import psycopg
from fastapi import Request
from fastapi.responses import JSONResponse

from app.core.database import DatabaseConfigurationError

logger = logging.getLogger(__name__)


async def database_exception_handler(
    request: Request,
    exc: psycopg.OperationalError | DatabaseConfigurationError,
):
    logger.error("Database operation unavailable")
    return JSONResponse(
        status_code=503,
        content={"detail": "Database is unavailable"},
    )
