from logging.config import fileConfig
from alembic import context
from sqlalchemy import create_engine, pool
from backend.app.core.config import settings
from backend.app.db.base import Base
import backend.app.models

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata

arguments = context.get_x_argument(as_dictionary=True)
environment = arguments.get("environment", "development")

if environment not in {"development", "testing"}:
    raise ValueError("Invalid migration environment")

if settings.db_name == settings.db_test_name:
    raise ValueError("Development and testing databases must be different")

database_url = settings.get_database_url(testing=environment == "testing")


def run_migrations_offline() -> None:
    context.configure(url=database_url, target_metadata=target_metadata, literal_binds=True, dialect_opts={"paramstyle": "named"}, compare_type=True, compare_server_default=True)

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    engine = create_engine(database_url, poolclass=pool.NullPool, connect_args={"connect_timeout": 5})

    try:
        with engine.connect() as connection:
            context.configure(connection=connection, target_metadata=target_metadata, compare_type=True, compare_server_default=True)

            with context.begin_transaction():
                context.run_migrations()
    finally:
        engine.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
