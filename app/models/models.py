from datetime import datetime, timezone
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class Priority(Enum):
    LOW = "LOW"
    NORMAL = "NORMAL"
    HIGH = "HIGH"


class Status(Enum):
    IN_PROGRESS = "IN_PROGRESS"
    NEW = "NEW"
    RESOLVED = "RESOLVED"
    CLOSED = "CLOSED"


class Ticket(BaseModel):
    id: Optional[int] = None
    title: str = Field(min_length=1)
    description: str = Field(min_length=1)
    status: Status = Status.NEW
    priority: Priority = Priority.NORMAL
    created_at: float = Field(
        default_factory=lambda: datetime.now(timezone.utc).timestamp()
    )
