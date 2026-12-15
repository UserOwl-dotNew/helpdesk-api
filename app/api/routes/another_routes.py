import logging

from fastapi import Request
from fastapi.responses import JSONResponse

logger = logging.getLogger(__name__)


async def database_exception_handler(
    request: Request,
    exc: Exception,
):
    logger.error("Database operation unavailable")
    return JSONResponse(
        status_code=503,
        content={"detail": "Database is unavailable"},
    )
