from uuid import UUID

from sqlalchemy.exc import IntegrityError
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from idp_service.app.models.user import User


class UserRepository:
    """
    Repositorio de acceso a datos para usuarios.

    No contiene lógica de autenticación ni
    gestión de contraseñas.
    """

    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_by_id(
        self,
        user_id: UUID,
    ) -> User | None:
        """
        Busca un usuario por su UUID.
        """

        return await self.session.get(User, user_id)

    async def get_by_username(
        self,
        username: str,
    ) -> User | None:
        """
        Busca un usuario por su nombre.
        """

        statement = select(User).where(
            User.username == username
        )

        result = await self.session.exec(statement)

        return result.first()

    async def get_by_email(
        self,
        email: str,
    ) -> User | None:
        """
        Busca un usuario por su correo electrónico.
        """

        statement = select(User).where(
            User.email == email
        )

        result = await self.session.exec(statement)

        return result.first()

    async def create(
        self,
        user: User,
    ) -> User:
        """
        Añade un usuario a la sesión.

        La transacción se confirmará desde
        la capa de servicio.
        """

        self.session.add(user)

        await self.session.flush()

        return user

    async def update(
        self,
        user: User,
    ) -> User:
        """
        Actualiza un usuario existente.
        """

        self.session.add(user)

        await self.session.flush()

        return user

    async def delete(
        self,
        user: User,
    ) -> None:
        """
        Elimina un usuario.

        La operación queda pendiente
        hasta confirmar la transacción.
        """

        await self.session.delete(user)

        await self.session.flush()