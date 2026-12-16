from sqlalchemy import case, func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.models.models import Priority, Ticket
from app.models.schemas import TicketFilters


class TicketRepository:
    def __init__(self, session: Session):
        self.session = session

    def get_ticket_by_id(self, ticket_id: int, *, for_update: bool = False) -> Ticket | None:
        return self.session.get(Ticket, ticket_id, with_for_update=for_update or None)

    def get_tickets_count(self, *, visible_owner_id: int | None) -> int:
        statement = select(func.count()).select_from(Ticket)
        if visible_owner_id is not None:
            statement = statement.where(Ticket.owner_id == visible_owner_id)
        return self.session.execute(statement).scalar_one()

    def get_tickets(
        self, filters: TicketFilters, *, visible_owner_id: int | None
    ) -> tuple[list[Ticket], int]:
        conditions = []
        if visible_owner_id is not None:
            conditions.append(Ticket.owner_id == visible_owner_id)
        if filters.status is not None:
            conditions.append(Ticket.status == filters.status)
        if filters.owner_id is not None:
            conditions.append(Ticket.owner_id == filters.owner_id)
        if filters.created_after is not None:
            conditions.append(Ticket.created_at > filters.created_after)
        if filters.search is not None:
            conditions.append(or_(
                Ticket.title.icontains(filters.search, autoescape=True),
                Ticket.description.icontains(filters.search, autoescape=True),
            ))

        total = self.session.execute(
            select(func.count()).select_from(Ticket).where(*conditions)
        ).scalar_one()
        ordering = [Ticket.created_at.desc(), Ticket.id.desc()]
        if filters.sort == "priority":
            rank = case(
                (Ticket.priority == Priority.HIGH, 3),
                (Ticket.priority == Priority.NORMAL, 2),
                else_=1,
            )
            ordering.insert(0, rank.desc())

        page = self.session.scalars(
            select(Ticket)
            .options(joinedload(Ticket.owner))
            .where(*conditions)
            .order_by(*ordering)
            .limit(filters.limit)
            .offset(filters.offset)
        ).all()
        return list(page), total
