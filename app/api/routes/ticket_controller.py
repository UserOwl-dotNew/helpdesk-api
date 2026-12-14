
import logging

from fastapi import APIRouter
from app.models.schemas import UpdateTicketRequest, NewTicketRequest
from app.services.ticket_service import TicketService

router = APIRouter()
ticket_service = TicketService()
logger = logging.getLogger(__name__)


@router.post("", status_code=201)
async def create_ticket(ticket: NewTicketRequest):
    return ticket_service.create_ticket(ticket)


@router.get("")
def get_tickets():
    return ticket_service.get_tickets()


@router.get("/count")
def get_tickets_count():
    logger.info("/tickets/count")
    count = ticket_service.get_tickets_count()
    return {"count": count}


@router.get("/{ticket_id}")
def get_ticket(ticket_id: int):
    return ticket_service.get_ticket_by_id(ticket_id)


@router.patch("/{ticket_id}")
def update_some_fields(new_ticket: UpdateTicketRequest, ticket_id: int):
    logger.info(f"/tickets/{ticket_id}")
    return ticket_service.update_ticket(new_ticket, ticket_id)


@router.delete("/{ticket_id}")
def delete_ticket(ticket_id: int):
    return ticket_service.delete_ticket(ticket_id)
