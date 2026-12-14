import logging
from typing import List

from app.models.models import Ticket

logging.basicConfig(level=logging.INFO, format='%(asctime)s -%(levelname)s - %(message)s')


class TicketRepository:
    def __init__(self):
        self.tickets = {}

    def create_ticket(self, ticket: Ticket):
        ticket.id = self.tickets.__len__() + 1
        self.tickets[ticket.id] = ticket
        return ticket

    def get_ticket_by_id(self, ticket_id: int):
        if ticket_id <= len(self.tickets):
            return self.tickets.get(ticket_id)
        else:
            return None

    def get_tickets_count(self) -> int:
        return len(self.tickets)

    def get_tickets(self) -> List[Ticket]:
        return [value for value in self.tickets.values()]

    def update_ticket(self, new_ticket: Ticket):
        self.tickets[new_ticket.id] = new_ticket
        return self.get_ticket_by_id(new_ticket.id)

    def delete_ticket(self, ticket_id: int):
        return self.tickets.pop(ticket_id)
