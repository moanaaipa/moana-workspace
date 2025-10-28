from logging.config import fileConfig
from sqlalchemy import create_engine, pool
from alembic import context
from core.config import config as app_config
from models.base import Base

# This is the Alembic Config object, which provides access to the values within the .ini file in use.
alembic_config = context.config

# Set up loggers
if alembic_config.config_file_name is not None:
    fileConfig(alembic_config.config_file_name)

# Set the metadata for 'autogenerate' support
target_metadata = Base.metadata

def get_url():
    """Fetch the appropriate database URL based on the environment."""
    if app_config.ENVIRONMENT == "production":
        print("Using production database...")
        return app_config.DB_URL  # Use production DB URL
    else:
        print("Using development database...")
        return app_config.DB_URL  # Use development DB URL

def run_migrations_offline():
    """Run migrations in 'offline' mode."""
    url = get_url()
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()

def run_migrations_online():
    """Run migrations in 'online' mode."""
    connectable = create_engine(
        get_url(),
        poolclass=pool.NullPool
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata
        )

        with context.begin_transaction():
            context.run_migrations()

if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
