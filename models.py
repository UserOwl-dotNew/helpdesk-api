from pydantic import BaseModel


class Ticket(BaseModel):
    id: int = None
    title: str = None
    description: str = None
    status: str = None


class NewTicketRequest(BaseModel):
    title: str
    description: str


class UpdateTicketRequest(BaseModel):
    title: str
    description: str
    status: str
