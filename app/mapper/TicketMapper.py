from app.models.models import Ticket
from app.models.schemas import TicketDto, NewTicketRequest


def to_ticket_entity(ticket: NewTicketRequest) -> Ticket:
    return Ticket(
        title=ticket.title,
        description=ticket.description,
        owner_id=ticket.owner_id,
    )


def to_ticket_dto(ticket: Ticket) -> TicketDto:
    return TicketDto(
        id=ticket.id,
        owner_id=ticket.owner_id,
        title=ticket.title,
        description=ticket.description,
        status=ticket.status,
        priority=ticket.priority,
    )
