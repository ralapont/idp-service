import asyncio
import asyncpg

from idp_service.app.core.vault import VaultService


async def main():

    credentials = VaultService().get_database_credentials()

    connection = None

    try:
        print("Probando conexión directa con asyncpg...")

        connection = await asyncpg.connect(
            host="127.0.0.1",
            port=int(credentials["port"]),
            user=credentials["username"],
            password=credentials["password"],
            database=credentials["database"],
            ssl=False,
            timeout=10,
        )

        result = await connection.fetchrow(
            "SELECT current_user, current_database()"
        )

        print("Conexión correcta con PostgreSQL")
        print(dict(result))

    except Exception as error:
        print(f"Error: {type(error).__name__}: {error}")

    finally:
        if connection is not None:
            await connection.close()


if __name__ == "__main__":
    asyncio.run(main())