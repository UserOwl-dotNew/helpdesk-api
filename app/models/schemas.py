from pydantic import BaseModel, Field

from app.models.models import Status, Priority


class NewTicketRequest(BaseModel):
    title: str = Field(min_length=3, max_length=120)
    description: str = Field(min_length=10)


class UpdateTicketRequest(BaseModel):
    title: str = Field(min_length=3, max_length=120)
    description: str = Field(min_length=10)
    status: Status
    priority: Priority


class TicketDto(BaseModel):
    title: str = None
    description: str = None
    status: Status = None
    priority: Priority = None
