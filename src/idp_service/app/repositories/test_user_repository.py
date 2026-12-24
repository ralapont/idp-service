import asyncio

from idp_service.app.db.session import (
    engine,
    get_session,
)

from idp_service.app.repositories.user_repository import (
    UserRepository,
)


async def main():

    async for session in get_session():

        repository = UserRepository(session)

        user = await repository.get_by_username(
            "rafael"
        )

        if user is None:
            print("Usuario no encontrado")
        else:
            print("Usuario encontrado")
            print(f"ID: {user.id}")
            print(f"Username: {user.username}")
            print(f"Email: {user.email}")

    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
    