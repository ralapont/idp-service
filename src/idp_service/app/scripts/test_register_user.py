import asyncio
from getpass import getpass
from uuid import uuid4

from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from idp_service.app.core.security import verify_password
from idp_service.app.db.session import engine
from idp_service.app.models.links import UserRoleLink
from idp_service.app.models.role import Role
from idp_service.app.models.user import User
from idp_service.app.schemas.user import UserCreate
from idp_service.app.services.user_service import UserService


async def main() -> None:

    # Generamos un identificador para esta prueba
    suffix = uuid4().hex[:8]

    username = f"test_{suffix}"
    email = f"{username}@example.com"

    print("=== Prueba de registro de usuario ===")
    print(f"Usuario: {username}")
    print(f"Email: {email}")

    password = getpass("Contraseña de prueba: ")

    # Validamos los datos de entrada
    user_data = UserCreate(
        username=username,
        email=email,
        password=password,
    )

    try:
        # Primera sesión: registrar el usuario
        async with AsyncSession(
            engine,
            expire_on_commit=False,
        ) as session:

            service = UserService(session)

            registered_user = await service.register_user(
                user_data
            )

            user_id = registered_user.id

            print("\nUsuario registrado correctamente")
            print(f"ID: {user_id}")
            print(f"Username: {registered_user.username}")
            print(f"Email: {registered_user.email}")

        # Segunda sesión: comprobar lo guardado
        async with AsyncSession(
            engine,
            expire_on_commit=False,
        ) as session:

            user = await session.get(User, user_id)

            assert user is not None, (
                "El usuario no se ha encontrado en PostgreSQL"
            )

            # Comprobamos el hash
            assert user.password_hash.startswith("$argon2"), (
                "La contraseña no tiene formato Argon2"
            )

            assert verify_password(
                password,
                user.password_hash,
            ), "La contraseña no coincide con su hash"

            print("\nHash Argon2 verificado correctamente")

            # Comprobamos la asignación del rol
            statement = (
                select(Role)
                .join(
                    UserRoleLink,
                    UserRoleLink.role_id == Role.id,
                )
                .where(UserRoleLink.user_id == user_id)
            )

            result = await session.exec(statement)
            roles = result.all()

            role_names = [role.name for role in roles]

            assert "user" in role_names, (
                "El usuario no tiene asignado el rol 'user'"
            )

            print("Roles asignados:", role_names)

            print("\nTodas las comprobaciones superadas")

    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
    