
from datetime import datetime, timezone

from fastapi import APIRouter

from app.core.config import APP_NAME, APP_VERSION
from app.core.database import get_connection

router = APIRouter()


@router.get("/")
def root():
    return {"name": APP_NAME}


@router.get("/health")
def health():
    return {"status": "ok"}


@router.get("/info")
def info():
    return {
        "version": APP_VERSION,
        "description": "Система обработки заявок технической поддержки"
    }


@router.get("/time")
def get_time():
    local_time = datetime.now().astimezone()

    return {
        "local_time": local_time.isoformat(),
        "utc_time": local_time.astimezone(timezone.utc).isoformat()
    }


@router.get("/system/version")
def get_version():
    return {"version": APP_VERSION}


@router.get("/health/db")
def database_health():
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute("SELECT 1")

    return {"status": "ok"}