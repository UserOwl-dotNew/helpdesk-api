from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.core.database import DbSession
from app.models.schemas import (
    CommentDto, CommentListItem, NewCommentRequest, NewTicketRequest,
    TicketDto, TicketFilters, TicketPage, UpdateTicketRequest,
)
from app.services.ticket_service import TicketService

router = APIRouter()


def get_ticket_service(session: DbSession) -> TicketService:
    return TicketService(session)


TicketServiceDep = Annotated[TicketService, Depends(get_ticket_service)]


@router.post("", status_code=201)
def create_ticket(ticket: NewTicketRequest, ticket_service: TicketServiceDep) -> TicketDto:
    return ticket_service.create_ticket(ticket)


@router.get("")
def get_tickets(
    filters: Annotated[TicketFilters, Query()], ticket_service: TicketServiceDep
) -> TicketPage:
    return ticket_service.get_tickets(filters)


@router.get("/count")
def get_tickets_count(ticket_service: TicketServiceDep):
    return {"count": ticket_service.get_tickets_count()}


@router.get("/{ticket_id}")
def get_ticket(ticket_id: int, ticket_service: TicketServiceDep):
    return ticket_service.get_ticket_by_id(ticket_id)


@router.patch("/{ticket_id}")
def update_some_fields(new_ticket: UpdateTicketRequest, ticket_id: int, ticket_service: TicketServiceDep):
    return ticket_service.update_ticket(new_ticket, ticket_id)


@router.delete("/{ticket_id}")
def delete_ticket(ticket_id: int, ticket_service: TicketServiceDep):
    return ticket_service.delete_ticket(ticket_id)


@router.post("/{ticket_id}/comments", status_code=201)
def create_comment(
    ticket_id: int, comment: NewCommentRequest, ticket_service: TicketServiceDep
) -> CommentDto:
    return ticket_service.create_comment(ticket_id, comment)


@router.get("/{ticket_id}/comments")
def get_comments(ticket_id: int, ticket_service: TicketServiceDep) -> list[CommentListItem]:
    return ticket_service.get_comments(ticket_id)
