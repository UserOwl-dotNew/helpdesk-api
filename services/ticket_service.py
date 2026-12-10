import logging
from typing import List

from fastapi import HTTPException

from models import Ticket, NewTicketRequest, UpdateTicketRequest
from repositories.ticket_repository import TicketRepository

logging.basicConfig(level=logging.INFO, format='%(asctime)s -%(levelname)s - %(message)s')


def to_ticket_entity(ticket: NewTicketRequest) -> Ticket:
    new_ticket = Ticket()
    new_ticket.title = ticket.title
    new_ticket.description = ticket.description
    new_ticket.status = "NEW"
    return new_ticket


def update_to_ticket_entity(ticket: UpdateTicketRequest) -> Ticket:
    new_ticket = Ticket()
    new_ticket.title = ticket.title
    new_ticket.description = ticket.description
    new_ticket.status = "NEW"
    return new_ticket


class TicketService:
    def __init__(self):
        self.ticket_repo = TicketRepository()

    def create_ticket(self, ticket: NewTicketRequest) -> Ticket:
        new_ticket = to_ticket_entity(ticket)
        return self.ticket_repo.create_ticket(new_ticket)

    def get_ticket_by_id(self, ticket_id: int) -> Ticket:
        ticket = self.ticket_repo.get_ticket_by_id(ticket_id)

        if ticket is None:
            raise HTTPException(status_code=404, detail=f"Ticket not found with id={ticket_id}")

        return ticket

    def get_tickets_count(self):
        return self.ticket_repo.get_tickets_count()

    def get_tickets(self):
        return self.ticket_repo.get_tickets()

    def update_ticket(self, new_ticket: UpdateTicketRequest, ticket_id: int) -> Ticket:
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
            return ticket

        if new_ticket.title is not None:
            ticket.title = new_ticket.title
        if new_ticket.description is not None:
            ticket.description = new_ticket.description
        if new_ticket.status is not None:
            ticket.status = new_ticket.status

        return self.ticket_repo.update_ticket(ticket)

    def delete_ticket(self, ticket_id: int):
        try:
            return self.ticket_repo.delete_ticket(ticket_id)
        except KeyError as e:
            logging.warning(f"error={e}")
            raise HTTPException(status_code=404, detail=f"Ticket not found with id={ticket_id}")
