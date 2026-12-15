import logging

from fastapi import HTTPException

from app.mapper.TicketMapper import to_ticket_entity, to_ticket_dto
from app.models.models import Ticket
from app.models.schemas import UpdateTicketRequest, TicketDto, NewTicketRequest
from app.repositories.ticket_repository import TicketRepository

logger = logging.getLogger(__name__)


class TicketService:
    def __init__(self):
        self.ticket_repo = TicketRepository()

    def get_ticket_or_404(self, ticket_id: int) -> Ticket:
        ticket = self.ticket_repo.get_ticket_by_id(ticket_id)
        if ticket is None:
            raise HTTPException(
                status_code=404,
                detail=f"Ticket not found with id={ticket_id}",
            )
        return ticket

    def create_ticket(self, ticket: NewTicketRequest) -> TicketDto:
        entity = self.ticket_repo.create_ticket(to_ticket_entity(ticket))
        logger.info("Ticket created: id=%s", entity.id)
        return to_ticket_dto(entity)

    def get_ticket_by_id(self, ticket_id: int) -> TicketDto:
        return to_ticket_dto(self.get_ticket_or_404(ticket_id))

    def get_tickets_count(self) -> int:
        return self.ticket_repo.get_tickets_count()

    def get_tickets(self) -> list[TicketDto]:
        return [to_ticket_dto(ticket) for ticket in self.ticket_repo.get_tickets()]

    def update_ticket(
            self,
            new_ticket: UpdateTicketRequest,
            ticket_id: int
    ) -> TicketDto:

        ticket = self.get_ticket_or_404(ticket_id)

        updates = new_ticket.model_dump(exclude_unset=True)
        updated_ticket = ticket.model_copy(update=updates)

        entity = self.ticket_repo.update_ticket(updated_ticket)

        if entity is None:
            raise HTTPException(
                status_code=404,
                detail=f"Ticket not found with id={ticket_id}"
            )

        logger.info("Ticket updated: id=%s", ticket_id)

        return to_ticket_dto(entity)

    def delete_ticket(self, ticket_id: int) -> TicketDto:

        entity = self.ticket_repo.delete_ticket(ticket_id)

        if entity is None:
            raise HTTPException(
                status_code=404,
                detail=f"Ticket not found with id={ticket_id}"
            )

        logger.info("Ticket deleted: id=%s", ticket_id)

        return to_ticket_dto(entity)
