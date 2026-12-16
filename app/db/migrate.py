"""Run migrations using the schema owner's credentials, not the API role."""
import argparse
import getpass
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy.exc import SQLAlchemyError

from app.core.config import DATABASE_URL
from app.db import DatabaseConfigurationError, postgres_url


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["baseline", "upgrade", "current", "check"])
    parser.add_argument("--user", default="postgres", help="Schema owner / migration role")
    args = parser.parse_args()
    try:
        url = postgres_url(DATABASE_URL)
        password = getpass.getpass(f"PostgreSQL password for {args.user}: ")
        config = Config(str(Path(__file__).resolve().parents[2] / "alembic.ini"))
        config.attributes["migration_url"] = url.set(username=args.user, password=password)
        if args.action == "baseline":
            # Never downgrade a previously migrated database: inspect current revision first.
            from sqlalchemy import create_engine, inspect, text
            owner_engine = create_engine(config.attributes["migration_url"], hide_parameters=True,
                                         connect_args={"connect_timeout": 3})
            try:
                with owner_engine.connect() as conn:
                    if inspect(conn).has_table("alembic_version"):
                        revisions = conn.execute(text("SELECT version_num FROM alembic_version")).scalars().all()
                        if revisions:
                            if len(revisions) != 1 or revisions[0] not in {"0001", "0002", "0003", "0004", "0005", "0006", "0007"}:
                                raise RuntimeError("Unexpected Alembic revision; refusing to alter the database.")
                            print("Baseline already registered:", revisions[0])
                            return
            finally:
                owner_engine.dispose()
            command.upgrade(config, "0001")
            print("Baseline registered.")
        elif args.action == "upgrade":
            command.upgrade(config, "head")
            print("Database upgraded to head.")
        elif args.action == "current":
            command.current(config, verbose=True)
        else:
            command.check(config)
    except (DatabaseConfigurationError, SQLAlchemyError) as exc:
        parser.exit(1, f"Database migration failed ({type(exc).__name__}). Check database, credentials and schema permissions.\n")


if __name__ == "__main__":
    main()
