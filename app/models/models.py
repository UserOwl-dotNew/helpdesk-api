from datetime import datetime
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
    id: Optional[int] = Field(None, description="Unique identifier for the ticket.")
    title: str = Field(None, min_length=1, description="Title of the ticket.")
    description: str = Field(None, min_length=1, description="Detailed description of the ticket.")
    status: Status = Field(Status.NEW, description="Status of the ticket.")
    priority: Priority = Field(Priority.NORMAL, description="Priority of the ticket")
    created_at: float = Field(datetime.now().timestamp(), description="Timestamp of when the ticket was created.")
