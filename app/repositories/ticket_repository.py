from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.models import Ticket


class TicketRepository:
    def __init__(self, session: Session):
        self.session = session

    def create_ticket(self, ticket: Ticket) -> Ticket:
        self.session.add(ticket)
        self.session.commit()
        return ticket

    def get_ticket_by_id(self, ticket_id: int) -> Ticket | None:
        return self.session.get(Ticket, ticket_id)

    def get_tickets_count(self) -> int:
        return self.session.execute(select(func.count()).select_from(Ticket)).scalar_one()

    def get_tickets(self) -> list[Ticket]:
        return list(self.session.scalars(select(Ticket).order_by(Ticket.id)))

    def update_ticket(self, ticket_id: int, updates: dict) -> Ticket | None:
        ticket = self.session.get(Ticket, ticket_id, with_for_update=True)
        if ticket is None:
            return None

        for field, value in updates.items():
            setattr(ticket, field, value)

        self.session.commit()
        return ticket

    def delete_ticket(self, ticket_id: int) -> Ticket | None:
        ticket = self.session.get(Ticket, ticket_id, with_for_update=True)
        if ticket is None:
            return None

        self.session.delete(ticket)
        self.session.commit()
        return ticket
