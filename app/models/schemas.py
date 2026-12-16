from datetime import datetime
from typing import Annotated, Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, EmailStr, Field, SecretStr, StringConstraints, field_validator

from app.models.models import Status, Priority, Role


UserId = Annotated[int, Field(gt=0, le=2**63 - 1)]
DisplayName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
CommentText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1000)]


class TicketFilters(BaseModel):
    status: Status | None = None
    owner_id: UserId | None = None
    created_after: AwareDatetime | None = None
    search: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)] | None = None
    limit: int = Field(default=20, ge=1, le=100)
    offset: int = Field(default=0, ge=0, le=2**63 - 1)
    sort: Literal["created_at", "priority"] = "created_at"

    @field_validator("status", mode="before")
    @classmethod
    def normalize_status(cls, value):
        return value.upper() if isinstance(value, str) else value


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


class PersonSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    display_name: str


class TicketListItem(TicketDto):
    model_config = ConfigDict(from_attributes=True)

    created_at: datetime
    owner: PersonSummary | None


class TicketPage(BaseModel):
    items: list[TicketListItem]
    total: int
    limit: int
    offset: int


class NewUserRequest(BaseModel):
    email: EmailStr = Field(max_length=254)
    display_name: DisplayName


class UserDto(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    display_name: str


class NewCommentRequest(BaseModel):
    author_id: UserId | None = None
    text: CommentText


class CommentDto(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    ticket_id: int
    author_id: int
    text: str
    created_at: datetime


class CommentListItem(CommentDto):
    author: PersonSummary



class RegisterRequest(BaseModel):
    email: EmailStr = Field(max_length=254)
    password: SecretStr = Field(min_length=12, max_length=128)
    display_name: DisplayName | None = None


class LoginRequest(BaseModel):
    email: EmailStr = Field(max_length=254)
    password: SecretStr = Field(min_length=1, max_length=128)


class AccountDto(UserDto):
    is_active: bool
    role: Role


class AccessTokenDto(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int
