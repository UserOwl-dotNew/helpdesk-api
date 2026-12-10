from models import Ticket


def create_ticket(title, description, status):
    tickets = []
    id_counter = 0

    # Create a new ticket and assign it an ID
    new_ticket = Ticket(title, description, status)
    new_ticket.id = id_counter
    tickets.append(new_ticket)
    id_counter += 1

    return tickets
