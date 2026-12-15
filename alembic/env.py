from alembic import context
from sqlalchemy import create_engine

from app.core.database import engine
from app.models.models import Ticket


target_metadata = Ticket.metadata


def run_migrations() -> None:
    if context.is_offline_mode():
        context.configure(dialect_name="postgresql", target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()
        return

    migration_url = context.config.attributes.get("migration_url")
    migration_engine = engine
    if migration_url is not None:
        migration_engine = create_engine(
            migration_url, hide_parameters=True, connect_args={"connect_timeout": 3}
        )

    try:
        with migration_engine.connect() as connection:
            context.configure(
                connection=connection,
                target_metadata=target_metadata,
                compare_server_default=True,
            )
            with context.begin_transaction():
                context.run_migrations()
    finally:
        if migration_url is not None:
            migration_engine.dispose()


run_migrations()
