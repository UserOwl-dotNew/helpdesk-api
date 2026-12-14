import logging

import uvicorn
from fastapi import FastAPI

from app.api.routes.ticket_controller import router as tickets_router
from app.api.routes.system_controller import router as system_router
from app.core.config import APP_NAME, DEBUG, APP_VERSION

logging.basicConfig(
    level=logging.DEBUG if DEBUG else logging.INFO,
    format="%(asctime)s - %(levelname)s - %(name)s - %(message)s"
)

app = FastAPI(
    title=APP_NAME,
    debug=DEBUG,
    version=APP_VERSION
)

app.include_router(
    tickets_router,
    prefix="/tickets",
    tags=["tickets"]
)

app.include_router(
    system_router,
    tags=["system"]
)

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)
