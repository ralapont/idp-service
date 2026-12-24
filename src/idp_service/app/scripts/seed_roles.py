import asyncio

from sqlalchemy.exc import IntegrityError
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from idp_service.app.db.session import engine
from idp_service.app.models.role import Role


async def create_default_role(session: AsyncSession) -> None:
    """
    Crea el rol predeterminado 'user' si no existe.
    """

    statement = select(Role).where(
        Role.name == "user"
    )

    result = await session.exec(statement)

    role = result.first()

    if role is not None:
        print("El rol 'user' ya existe.")
        print(f"ID: {role.id}")
        return

    role = Role(
        name="user",
        description="Rol predeterminado para usuarios registrados",
    )

    session.add(role)

    try:
        await session.commit()
        await session.refresh(role)

        print("Rol 'user' creado correctamente.")
        print(f"ID: {role.id}")

    except IntegrityError:
        await session.rollback()

        # Otra ejecución podría haber creado el rol
        # después de nuestra consulta inicial.
        result = await session.exec(statement)
        existing_role = result.first()

        if existing_role is None:
            raise

        print("El rol 'user' ya había sido creado.")
        print(f"ID: {existing_role.id}")


async def main() -> None:
    try:
        async with AsyncSession(
            engine,
            expire_on_commit=False,
        ) as session:
            await create_default_role(session)

    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
    