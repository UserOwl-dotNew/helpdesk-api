from app.models.models import Ticket
from app.models.schemas import TicketDto, NewTicketRequest


def to_ticket_entity(ticket: NewTicketRequest) -> Ticket:
    return Ticket(
        title=ticket.title,
        description=ticket.description,
    )


def to_ticket_dto(ticket: Ticket) -> TicketDto:
    return TicketDto(
        title=ticket.title,
        description=ticket.description,
        status=ticket.status,
        priority=ticket.priority,
    )
