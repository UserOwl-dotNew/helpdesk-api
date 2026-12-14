from app.models.models import Ticket


class TicketRepository:
    def __init__(self):
        self.tickets: dict[int, Ticket] = {}
        self._next_id = 1

    def create_ticket(self, ticket: Ticket) -> Ticket:
        ticket.id = self._next_id
        self._next_id += 1
        self.tickets[ticket.id] = ticket
        return ticket

    def get_ticket_by_id(self, ticket_id: int) -> Ticket | None:
        return self.tickets.get(ticket_id)

    def get_tickets_count(self) -> int:
        return len(self.tickets)

    def get_tickets(self) -> list[Ticket]:
        return list(self.tickets.values())

    def update_ticket(self, new_ticket: Ticket) -> Ticket:
        if new_ticket.id is None or new_ticket.id not in self.tickets:
            raise KeyError(new_ticket.id)
        self.tickets[new_ticket.id] = new_ticket
        return new_ticket

    def delete_ticket(self, ticket_id: int) -> Ticket:
        return self.tickets.pop(ticket_id)
