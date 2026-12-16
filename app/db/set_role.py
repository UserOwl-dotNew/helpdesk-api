"""Assign a role to a registered account from a trusted local terminal."""
import argparse

from sqlalchemy import select

from app.core.database import SessionLocal
from app.models.models import Role, User


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("email")
    parser.add_argument("role", choices=[role.value for role in Role])
    args = parser.parse_args()
    role = Role(args.role)

    with SessionLocal.begin() as session:
        user = session.scalar(select(User).where(User.email == args.email).with_for_update())
        if user is None or user.password_hash is None or not user.is_active:
            parser.exit(1, "An active registered account is required.\n")
        user.role = role

    print(f"Account role updated to {role.value}.")


if __name__ == "__main__":
    main()
