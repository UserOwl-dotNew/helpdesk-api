from datetime import datetime
from enum import Enum

from sqlalchemy import BigInteger, CheckConstraint, DateTime, Enum as SqlEnum
from sqlalchemy import Identity, String, Text, func, text
from sqlalchemy.orm import Mapped, mapped_column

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
