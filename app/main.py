import logging

import uvicorn
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError, OperationalError, TimeoutError as DatabaseTimeoutError

from app.api.routes.another_routes import database_exception_handler
from app.api.routes.auth_controller import router as auth_router
from app.core.database import DatabaseConfigurationError
from app.core.event_logging import log_request
from app.api.routes.ticket_controller import router as tickets_router
from app.api.routes.user_controller import router as users_router
from app.api.routes.system_controller import router as system_router
from app.core.config import APP_NAME, DEBUG, APP_VERSION

logging.basicConfig(
    level=logging.DEBUG if DEBUG else logging.INFO,
    format="%(asctime)s - %(levelname)s - %(name)s - %(message)s"
)

app = FastAPI(
    title=APP_NAME,
    debug=False,
    version=APP_VERSION
)

logging.getLogger("uvicorn.access").disabled = True
app.middleware("http")(log_request)

app.add_exception_handler(OperationalError, database_exception_handler)
app.add_exception_handler(DatabaseTimeoutError, database_exception_handler)
app.add_exception_handler(DatabaseConfigurationError, database_exception_handler)

@app.exception_handler(RequestValidationError)
async def safe_validation_error(request: Request, error: RequestValidationError):
    if request.url.path.rstrip("/").endswith(("/auth/register", "/auth/login")):
        return JSONResponse(status_code=422, content={"detail": "Invalid registration or login data"})
    return JSONResponse(status_code=422, content={"detail": "Invalid request data"})


@app.exception_handler(IntegrityError)
async def safe_integrity_error(request: Request, error: IntegrityError):
    return JSONResponse(status_code=409, content={"detail": "Data conflict"})


app.include_router(auth_router, tags=["auth"])

app.include_router(
    tickets_router,
    tags=["tickets"]
)

app.include_router(users_router, tags=["users"])

app.include_router(
    system_router,
    tags=["system"]
)

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)
