from app.core.database import get_connection
from app.models.models import Ticket


class TicketRepository:
    def create_ticket(self, ticket: Ticket) -> Ticket:
        with get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO tickets (
                        title,
                        description,
                        status,
                        priority
                    )
                    VALUES (%s, %s, %s, %s)
                    RETURNING *
                    """,
                    (
                        ticket.title,
                        ticket.description,
                        ticket.status.value,
                        ticket.priority.value
                    )
                )

                row = cursor.fetchone()

                return Ticket.model_validate(row)

    def get_ticket_by_id(self, ticket_id: int) -> Ticket | None:
        with get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    "SELECT * FROM tickets WHERE id = %s",
                    (ticket_id,)
                )

                row = cursor.fetchone()

                if row is None:
                    return None

                return Ticket.model_validate(row)

    def get_tickets_count(self) -> int:
        with get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    "SELECT COUNT(*) AS count FROM tickets"
                )

                row = cursor.fetchone()

                return row["count"]

    def get_tickets(self) -> list[Ticket]:
        with get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    "SELECT * FROM tickets ORDER BY id"
                )

                rows = cursor.fetchall()

                return [
                    Ticket.model_validate(row)
                    for row in rows
                ]

    def update_ticket(self, new_ticket: Ticket) -> Ticket | None:
        with get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    UPDATE tickets
                    SET title = %s,
                        description = %s,
                        status = %s,
                        priority = %s
                    WHERE id = %s
                    RETURNING *
                    """,
                    (
                        new_ticket.title,
                        new_ticket.description,
                        new_ticket.status.value,
                        new_ticket.priority.value,
                        new_ticket.id
                    )
                )

                row = cursor.fetchone()

                if row is None:
                    return None

                return Ticket.model_validate(row)

    def delete_ticket(self, ticket_id: int) -> Ticket | None:
        with get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    DELETE FROM tickets
                    WHERE id = %s
                    RETURNING *
                    """,
                    (ticket_id,)
                )

                row = cursor.fetchone()

                if row is None:
                    return None

                return Ticket.model_validate(row)
