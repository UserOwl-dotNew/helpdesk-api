from datetime import datetime, timezone

from fastapi import FastAPI

app = FastAPI(title="Helpdesk API")


@app.get("/")
def root():
    return {"name": "Helpdesk API"}


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/info")
def info():
    return {
        "version": "1.0.0",
        "description": "Система обработки заявок технической поддержки"
    }

@app.get("/time")
def get_time():
    return {
        "local_time": datetime.now().astimezone().isoformat(),
        "utc_time": datetime.now(timezone.utc).isoformat()
    }
