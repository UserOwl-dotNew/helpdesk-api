import logging

from fastapi import HTTPException

from app.mapper.TicketMapper import to_ticket_entity, to_ticket_dto, update_to_ticket_entity
from app.repositories.ticket_repository import TicketRepository
from app.models.schemas import UpdateTicketRequest, TicketDto, NewTicketRequest

logging.basicConfig(level=logging.INFO, format='%(asctime)s -%(levelname)s - %(message)s')


class TicketService:
    def __init__(self):
        self.ticket_repo = TicketRepository()

    def create_ticket(self, ticket: NewTicketRequest) -> TicketDto:
        ticket = to_ticket_entity(ticket)
        entity = self.ticket_repo.create_ticket(ticket)
        return to_ticket_dto(entity)

    def get_ticket_by_id(self, ticket_id: int) -> TicketDto:
        ticket = self.ticket_repo.get_ticket_by_id(ticket_id)

        if ticket is None:
            raise HTTPException(status_code=404, detail=f"Ticket not found with id={ticket_id}")

        return to_ticket_dto(ticket)

    def get_tickets_count(self):
        return self.ticket_repo.get_tickets_count()

    def get_tickets(self):
        return [to_ticket_dto(value) for value in self.ticket_repo.get_tickets()]

    def update_ticket(self, new_ticket: UpdateTicketRequest, ticket_id: int) -> TicketDto:
        logging.info("update_ticket start")
        if new_ticket is None:
            logging.warning(f"Ticket not found with id={ticket_id}")
            raise HTTPException(status_code=404, detail=f"Ticket not found with id={ticket_id}")

        ticket = self.ticket_repo.get_ticket_by_id(ticket_id)

        logging.info("ticket: {ticket}".format(ticket=ticket))

        if ticket is None:
            logging.info("ticket is none")
            save_ticket = update_to_ticket_entity(new_ticket)
            ticket = self.ticket_repo.create_ticket(save_ticket)
            logging.info(f"add ticket: {ticket}")
            return to_ticket_dto(ticket)

        if new_ticket.title is not None:
            ticket.title = new_ticket.title
        if new_ticket.description is not None:
            ticket.description = new_ticket.description
        if new_ticket.status is not None:
            ticket.status = new_ticket.status
        if new_ticket.priority is not None:
            ticket.priority = new_ticket.priority

        return to_ticket_dto(self.ticket_repo.update_ticket(ticket))

    def delete_ticket(self, ticket_id: int):
        try:
            return to_ticket_dto(self.ticket_repo.delete_ticket(ticket_id))
        except KeyError as e:
            logging.warning(f"error={e}")
            raise HTTPException(status_code=404, detail=f"Ticket not found with id={ticket_id}")
