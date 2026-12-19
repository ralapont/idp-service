from collections.abc import AsyncGenerator

from sqlalchemy import URL
from sqlalchemy.ext.asyncio import create_async_engine
from sqlmodel.ext.asyncio.session import AsyncSession

from idp_service.app.core.vault import VaultService


def get_database_url() -> URL:

    vault = VaultService()

    credentials = vault.get_database_credentials()

    return URL.create(
        drivername="postgresql+asyncpg",
        username=credentials["username"],
        password=credentials["password"],
        host=credentials["host"],
        port=int(credentials["port"]),
        database=credentials["database"],
    )


DATABASE_URL = get_database_url()


engine = create_async_engine(
    DATABASE_URL,
    echo=False,
    pool_pre_ping=True,
)


async def get_session() -> AsyncGenerator[AsyncSession, None]:

    async with AsyncSession(
        engine,
        expire_on_commit=False,
    ) as session:

        yield session