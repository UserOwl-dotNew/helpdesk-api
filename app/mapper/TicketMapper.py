from app.models.models import Ticket, Status, Priority
from app.models.schemas import UpdateTicketRequest, TicketDto, NewTicketRequest


def to_ticket_entity(ticket: NewTicketRequest) -> Ticket:
    new_ticket = Ticket()
    new_ticket.title = ticket.title
    new_ticket.description = ticket.description
    new_ticket.status = Status.NEW
    new_ticket.priority = Priority.NORMAL
    return new_ticket


def update_to_ticket_entity(ticket: UpdateTicketRequest) -> Ticket:
    new_ticket = Ticket()
    new_ticket.title = ticket.title
    new_ticket.description = ticket.description
    new_ticket.status = Status.NEW
    new_ticket.priority = Priority.NORMAL
    return new_ticket


def to_ticket_dto(ticket: Ticket) -> TicketDto:
    dto = TicketDto()
    dto.title = ticket.title
    dto.description = ticket.description
    dto.status = ticket.status
    dto.priority = ticket.priority
    return dto


