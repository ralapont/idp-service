import asyncio
from getpass import getpass

from sqlmodel.ext.asyncio.session import AsyncSession

from idp_service.app.db.session import engine

from idp_service.app.services.auth_service import (
    AuthService,
    InvalidCredentialsError,
)


async def main() -> None:

    print("=== Prueba de autenticación ===")

    username = input("Usuario: ").strip()
    password = getpass("Contraseña: ")

    try:
        async with AsyncSession(
            engine,
            expire_on_commit=False,
        ) as session:

            service = AuthService(session)

            try:
                user = await service.authenticate(
                    username=username,
                    password=password,
                )

                print("\nAutenticación correcta")
                print(f"ID: {user.id}")
                print(f"Username: {user.username}")
                print(f"Email: {user.email}")
                print(f"Activo: {user.is_active}")

            except InvalidCredentialsError:
                print("\nCredenciales incorrectas")

    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())