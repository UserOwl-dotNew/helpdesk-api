"""Load 60 reproducible Lab 8 fixtures while retaining existing tickets."""
from datetime import datetime, timedelta, timezone

from sqlalchemy import select, text

from app.core.database import SessionLocal
from app.models.models import Comment, Priority, Status, Ticket, User


def main() -> None:
    topics = ("VPN", "Printer", "Email", "Wi-Fi", "Account")
    statuses = tuple(Status)
    priorities = tuple(Priority)
    start = datetime(2026, 1, 1, tzinfo=timezone.utc)

    with SessionLocal.begin() as session:
        session.execute(text("SELECT pg_advisory_xact_lock(827081)"))
        users = []
        for number in range(1, 4):
            email = f"lab8-fixture-{number}@example.com"
            user = session.scalar(select(User).where(User.email == email))
            if user is None:
                user = User(email=email, display_name=f"Lab 8 Operator {number}")
                session.add(user)
            users.append(user)

        existing = set(session.scalars(select(Ticket.title).where(
            Ticket.title.startswith("[LAB8] "),
        )))
        created = 0
        for index in range(60):
            topic = topics[index % len(topics)]
            title = f"[LAB8] {index + 1:02d} {topic}"
            if title in existing:
                continue
            ticket = Ticket(
                title=title,
                description=f"{topic} support request from the Lab 8 dataset.",
                owner=users[index % len(users)],
                status=statuses[index % len(statuses)],
                priority=priorities[(index // 2) % len(priorities)],
                created_at=start + timedelta(days=index),
            )
            if index == 0:
                ticket.comments = [
                    Comment(author=user, text=f"Review by {user.display_name}.") for user in users
                ]
            session.add(ticket)
            created += 1

    print(f"Lab 8: {created} tickets added; seed contains 60 fixtures.")


if __name__ == "__main__":
    main()
