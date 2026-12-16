from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.mapper.TicketMapper import to_ticket_dto, to_ticket_entity
from app.models.models import Comment, Role, Status, Ticket, User
from app.models.schemas import (
    CommentDto, CommentListItem, NewCommentRequest, NewTicketRequest,
    TicketDto, TicketFilters, TicketListItem, TicketPage, UpdateTicketRequest,
)
from app.repositories.ticket_repository import TicketRepository

ALLOWED_TRANSITIONS = {
    Status.NEW: {Status.IN_PROGRESS},
    Status.IN_PROGRESS: {Status.RESOLVED},
    Status.RESOLVED: {Status.CLOSED, Status.IN_PROGRESS},
    Status.CLOSED: set(),
}


class TicketService:
    def __init__(self, session: Session, actor: User):
        self.session = session
        self.ticket_repo = TicketRepository(session)
        self.actor = actor
        self.visible_owner_id = None if actor.role == Role.ADMIN else actor.id

    def check_owner(self, owner_id: int | None) -> None:
        if self.visible_owner_id is not None and owner_id != self.visible_owner_id:
            raise HTTPException(403, "Access denied")

    def get_ticket_or_404(self, ticket_id: int, *, for_update: bool = False) -> Ticket:
        ticket = self.ticket_repo.get_ticket_by_id(ticket_id, for_update=for_update)
        if ticket is None:
            raise HTTPException(404, f"Ticket not found with id={ticket_id}")
        self.check_owner(ticket.owner_id)
        return ticket

    def get_user_or_404(self, user_id: int) -> User:
        # Keep the referenced user available until the write commits.
        user = self.session.get(User, user_id, with_for_update={"read": True, "key_share": True})
        if user is None:
            raise HTTPException(404, f"User not found with id={user_id}")
        return user

    def create_ticket(self, ticket: NewTicketRequest) -> TicketDto:
        with self.session.begin():
            entity = to_ticket_entity(ticket.model_copy(update={"owner_id": self.actor.id}))
            self.session.add(entity)
            self.session.flush()
            result = to_ticket_dto(entity)

        return result

    def get_ticket_by_id(self, ticket_id: int) -> TicketDto:
        return to_ticket_dto(self.get_ticket_or_404(ticket_id))

    def get_tickets_count(self) -> int:
        return self.ticket_repo.get_tickets_count(visible_owner_id=self.visible_owner_id)

    def get_tickets(self, filters: TicketFilters) -> TicketPage:
        tickets, total = self.ticket_repo.get_tickets(filters, visible_owner_id=self.visible_owner_id)
        return TicketPage(
            items=[TicketListItem.model_validate(ticket) for ticket in tickets],
            total=total,
            limit=filters.limit,
            offset=filters.offset,
        )

    def update_ticket(self, new_ticket: UpdateTicketRequest, ticket_id: int) -> TicketDto:
        updates = new_ticket.model_dump(exclude_unset=True)
        with self.session.begin():
            ticket = self.get_ticket_or_404(ticket_id, for_update=True)
            if "status" in updates:
                target = updates["status"]
                if self.actor.role != Role.ADMIN and Status.CLOSED in (ticket.status, target):
                    raise HTTPException(403, "Only administrators can change a closed status")
                if target not in ALLOWED_TRANSITIONS[ticket.status]:
                    raise HTTPException(
                        409, f"Status transition {ticket.status.value} -> {target.value} is not allowed"
                    )

            if "owner_id" in updates and self.actor.role != Role.ADMIN:
                raise HTTPException(403, "Only administrators can assign ownership")
            owner_id = updates.get("owner_id")
            if owner_id is not None:
                self.get_user_or_404(owner_id)
            for field, value in updates.items():
                setattr(ticket, field, value)

            self.session.flush()
            result = to_ticket_dto(ticket)

        return result

    def delete_ticket(self, ticket_id: int) -> TicketDto:
        with self.session.begin():
            ticket = self.get_ticket_or_404(ticket_id, for_update=True)
            result = to_ticket_dto(ticket)
            self.session.delete(ticket)

        return result

    def create_comment(self, ticket_id: int, request: NewCommentRequest) -> CommentDto:
        with self.session.begin():
            ticket = self.get_ticket_or_404(ticket_id, for_update=True)
            comment = Comment(ticket=ticket, author_id=self.actor.id, text=request.text)
            self.session.add(comment)
            self.session.flush()
            return CommentDto.model_validate(comment)

    def get_comments(self, ticket_id: int) -> list[CommentListItem]:
        # A single query distinguishes a missing ticket from a ticket with no comments.
        rows = self.session.execute(
            select(Ticket.owner_id, Comment)
            .select_from(Ticket)
            .outerjoin(Ticket.comments)
            .options(joinedload(Comment.author))
            .where(Ticket.id == ticket_id)
            .order_by(Comment.id)
        ).all()
        if not rows:
            raise HTTPException(404, f"Ticket not found with id={ticket_id}")
        self.check_owner(rows[0][0])
        return [CommentListItem.model_validate(comment) for _, comment in rows if comment is not None]
