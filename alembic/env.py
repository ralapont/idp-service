import asyncio

from logging.config import fileConfig

from alembic import context

from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import create_async_engine

from sqlmodel import SQLModel

# Importamos todos los modelos para registrar las tablas
import idp_service.app.models

# Reutilizamos la configuración de conexión
from idp_service.app.db.session import get_database_url


# Configuración de Alembic
config = context.config


# Configuración del sistema de logs
if config.config_file_name is not None:
    fileConfig(config.config_file_name)


# Metadata de SQLModel
target_metadata = SQLModel.metadata


def run_migrations_offline() -> None:
    """
    Ejecuta migraciones sin conexión activa.

    La URL se obtiene desde Vault.
    """

    database_url = get_database_url()

    context.configure(
        url=database_url.render_as_string(
            hide_password=False
        ),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={
            "paramstyle": "named"
        },
        compare_type=True,
    )

    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(
    connection: Connection,
) -> None:
    """
    Ejecuta las migraciones utilizando
    una conexión de SQLAlchemy.
    """

    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        compare_type=True,
    )

    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    """
    Crea una conexión asíncrona
    utilizando las credenciales de Vault.
    """

    database_url = get_database_url()

    connectable = create_async_engine(
        database_url,
        poolclass=pool.NullPool,
        echo=False,
    )

    try:
        async with connectable.connect() as connection:

            await connection.run_sync(
                do_run_migrations
            )

    finally:
        await connectable.dispose()


def run_migrations_online() -> None:
    """
    Ejecuta las migraciones en modo online.
    """

    asyncio.run(
        run_async_migrations()
    )


if context.is_offline_mode():

    run_migrations_offline()

else:

    run_migrations_online()