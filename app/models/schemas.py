from pydantic import BaseModel, Field, field_validator

from app.models.models import Status, Priority


class NewTicketRequest(BaseModel):
    title: str = Field(min_length=3, max_length=120)
    description: str = Field(min_length=10)


class UpdateTicketRequest(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=120)
    description: str | None = Field(default=None, min_length=10)
    status: Status | None = None
    priority: Priority | None = None

    @field_validator("title", "description", "status", "priority")
    @classmethod
    def reject_null(cls, value):
        if value is None:
            raise ValueError("Field must not be null")
        return value


class TicketDto(BaseModel):
    title: str
    description: str
    status: Status
    priority: Priority
