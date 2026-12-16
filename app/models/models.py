from __future__ import annotations

from datetime import datetime
from enum import Enum

from sqlalchemy import BigInteger, CheckConstraint, DateTime, Enum as SqlEnum
from sqlalchemy import ForeignKey, Identity, Index, String, Text, UniqueConstraint, func, text, true
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Priority(Enum):
    LOW = "LOW"
    NORMAL = "NORMAL"
    HIGH = "HIGH"


class Status(Enum):
    IN_PROGRESS = "IN_PROGRESS"
    NEW = "NEW"
    RESOLVED = "RESOLVED"
    CLOSED = "CLOSED"


class Ticket(Base):
    __tablename__ = "tickets"
    __table_args__ = (
        CheckConstraint("char_length(title) >= 3"),
        CheckConstraint("char_length(description) >= 10"),
        CheckConstraint("status IN ('NEW', 'IN_PROGRESS', 'RESOLVED', 'CLOSED')"),
        CheckConstraint("priority IN ('LOW', 'NORMAL', 'HIGH')"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    title: Mapped[str] = mapped_column(String(120))
    description: Mapped[str] = mapped_column(Text)
    status: Mapped[Status] = mapped_column(
        SqlEnum(Status, native_enum=False, length=20), server_default=text("'NEW'")
    )
    priority: Mapped[Priority] = mapped_column(
        SqlEnum(Priority, native_enum=False, length=10), server_default=text("'NORMAL'")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.current_timestamp()
    )
    updated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), onupdate=func.clock_timestamp()
    )
    category: Mapped[str] = mapped_column(String(50), server_default=text("'GENERAL'"))

    owner_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("users.id", name="fk_tickets_owner_id", ondelete="SET NULL"),
        index=True,
    )

    owner: Mapped[User | None] = relationship(back_populates="tickets")
    comments: Mapped[list[Comment]] = relationship(
        back_populates="ticket", passive_deletes=True, cascade="all, delete"
    )


Index("ix_tickets_status_created_at_id", Ticket.status, Ticket.created_at.desc(), Ticket.id.desc())


class Role(str, Enum):
    USER = "user"
    ADMIN = "admin"


class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        UniqueConstraint("email", name="uq_users_email"),
        CheckConstraint("role IN ('user', 'admin')", name="ck_users_role"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    email: Mapped[str] = mapped_column(String(254))
    display_name: Mapped[str] = mapped_column(String(100))
    password_hash: Mapped[str | None] = mapped_column(Text)
    is_active: Mapped[bool] = mapped_column(server_default=true())
    role: Mapped[Role] = mapped_column(
        SqlEnum(Role, values_callable=lambda roles: [role.value for role in roles],
                native_enum=False, length=5),
        server_default=text("'user'"),
    )

    tickets: Mapped[list[Ticket]] = relationship(back_populates="owner", passive_deletes=True)
    comments: Mapped[list[Comment]] = relationship(back_populates="author", passive_deletes="all")


class Comment(Base):
    __tablename__ = "comments"
    __table_args__ = (
        CheckConstraint("text ~ '[^[:space:]]'", name="ck_comments_text_not_blank"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    ticket_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("tickets.id", name="fk_comments_ticket_id", ondelete="CASCADE"),
        index=True,
    )
    author_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id", name="fk_comments_author_id", ondelete="RESTRICT"),
        index=True,
    )
    text: Mapped[str] = mapped_column(String(1000))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.current_timestamp()
    )

    ticket: Mapped[Ticket] = relationship(back_populates="comments")
    author: Mapped[User] = relationship(back_populates="comments")
