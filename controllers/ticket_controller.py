import logging
from datetime import datetime, timezone

from fastapi import FastAPI, Request, Response
from pydantic.v1 import BaseModel

from models import Ticket, NewTicketRequest, UpdateTicketRequest
from services.ticket_service import TicketService

app = FastAPI(title="Helpdesk API")

ticket_service = TicketService()

logging.basicConfig(level=logging.INFO)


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


@app.post("/tickets", status_code=201)
async def create_ticket(ticket: NewTicketRequest):
    return ticket_service.create_ticket(ticket)


@app.get("/tickets")
def get_tickets():
    return ticket_service.get_tickets()


@app.get("/tickets/count")
def get_tickets_count():
    logging.info("/tickets/count")
    count = ticket_service.get_tickets_count()
    return {"count": count}


@app.get("/tickets/{ticket_id}")
def get_ticket(ticket_id: int):
    return ticket_service.get_ticket_by_id(ticket_id)


@app.patch("/tickets/{ticket_id}")
def update_some_fields(new_ticket: UpdateTicketRequest, ticket_id: int):
    logging.info(f"/tickets/{ticket_id}")
    return ticket_service.update_ticket(new_ticket, ticket_id)


@app.delete("/tickets/{ticket_id}")
def delete_ticket(ticket_id: int):
    return ticket_service.delete_ticket(ticket_id)





