from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, EmailStr, Field, StringConstraints, field_validator

from app.models.models import Status, Priority


UserId = Annotated[int, Field(gt=0, le=2**63 - 1)]
DisplayName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
CommentText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1000)]


class NewTicketRequest(BaseModel):
    title: str = Field(min_length=3, max_length=120)
    description: str = Field(min_length=10)
    owner_id: UserId | None = None


class UpdateTicketRequest(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=120)
    description: str | None = Field(default=None, min_length=10)
    status: Status | None = None
    priority: Priority | None = None
    owner_id: UserId | None = None

    @field_validator("title", "description", "status", "priority")
    @classmethod
    def reject_null(cls, value):
        if value is None:
            raise ValueError("Field must not be null")
        return value


class TicketDto(BaseModel):
    id: int
    owner_id: int | None
    title: str
    description: str
    status: Status
    priority: Priority



class NewUserRequest(BaseModel):
    email: EmailStr = Field(max_length=254)
    display_name: DisplayName


class UserDto(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    display_name: str


class NewCommentRequest(BaseModel):
    author_id: UserId
    text: CommentText


class CommentDto(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    ticket_id: int
    author_id: int
    text: str
    created_at: datetime
