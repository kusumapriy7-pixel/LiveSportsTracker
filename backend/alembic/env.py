"""
Alembic environment configuration.
Connects to our database using settings from .env,
and points at our SQLAlchemy models so migrations are auto-generated.
"""

from logging.config import fileConfig
from sqlalchemy import engine_from_config, pool
from alembic import context
import sys
import os
from pathlib import Path

# ── Make sure our app is importable ────────────────────────────────────────
# Add the backend directory to Python's path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

# ── Load our app's settings and models ─────────────────────────────────────
from app.core.config import settings
from app.db.database import Base

# Import all models so Alembic can see every table
import app.models  # noqa: F401 — side-effect import registers all models

# ── Alembic config ──────────────────────────────────────────────────────────
config = context.config

# Override the sqlalchemy.url in alembic.ini with our .env value
config.set_main_option("sqlalchemy.url", settings.database_url)

# Set up logging from alembic.ini
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# This is what Alembic compares against to detect schema changes
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """
    Run migrations without a live database connection.
    Useful for generating SQL scripts to review before applying.
    """
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """
    Run migrations with a live database connection.
    This is the normal mode — creates/alters tables directly.
    """
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,       # detect column type changes
            compare_server_default=True,  # detect default value changes
        )
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
