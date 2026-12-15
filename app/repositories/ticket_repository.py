from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.models import Ticket


class TicketRepository:
    def __init__(self, session: Session):
        self.session = session

    def get_ticket_by_id(self, ticket_id: int, *, for_update: bool = False) -> Ticket | None:
        return self.session.get(Ticket, ticket_id, with_for_update=for_update or None)

    def get_tickets_count(self) -> int:
        return self.session.execute(select(func.count()).select_from(Ticket)).scalar_one()

    def get_tickets(self) -> list[Ticket]:
        return list(self.session.scalars(select(Ticket).order_by(Ticket.id)))
