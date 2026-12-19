import asyncio

from sqlalchemy import text

from idp_service.app.db.session import engine


async def test_connection():

    try:

        async with engine.connect() as connection:

            result = await connection.execute(
                text("SELECT version()")
            )

            version = result.scalar()

            print("Conexión correcta con PostgreSQL")
            print(f"Versión: {version}")

    except Exception as error:

        print("Error conectando con PostgreSQL")
        print(f"Detalle: {error}")

    finally:

        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(test_connection())