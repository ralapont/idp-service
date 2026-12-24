import asyncio

from sqlalchemy.exc import IntegrityError
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from idp_service.app.core.security import hash_password
from idp_service.app.models.links import UserRoleLink
from idp_service.app.models.role import Role
from idp_service.app.models.user import User
from idp_service.app.repositories.user_repository import UserRepository
from idp_service.app.schemas.user import UserCreate, UserRead


class UserAlreadyExistsError(Exception):
    """El usuario o correo electrónico ya existe."""


class DefaultRoleNotFoundError(Exception):
    """No existe el rol predeterminado."""


class UserService:
    """
    Gestiona las reglas de negocio relacionadas
    con los usuarios.
    """

    def __init__(self, session: AsyncSession):
        self.session = session
        self.repository = UserRepository(session)

    async def register_user(
        self,
        data: UserCreate,
    ) -> UserRead:
        """
        Registra un usuario y le asigna
        automáticamente el rol 'user'.
        """

        try:
            # 1. Comprobar nombre de usuario
            existing_user = (
                await self.repository.get_by_username(
                    data.username
                )
            )

            if existing_user is not None:
                raise UserAlreadyExistsError(
                    "El nombre de usuario ya está registrado."
                )

            # 2. Comprobar correo electrónico
            existing_email = (
                await self.repository.get_by_email(
                    str(data.email)
                )
            )

            if existing_email is not None:
                raise UserAlreadyExistsError(
                    "El correo electrónico ya está registrado."
                )

            # 3. Buscar el rol predeterminado
            statement = select(Role).where(
                Role.name == "user"
            )

            result = await self.session.exec(statement)
            default_role = result.first()

            if default_role is None:
                raise DefaultRoleNotFoundError(
                    "No existe el rol predeterminado 'user'."
                )

            # 4. Generar el hash de la contraseña
            hashed_password = await asyncio.to_thread(
                hash_password,
                data.password,
            )

            # 5. Crear el usuario
            user = User(
                username=data.username,
                email=str(data.email),
                password_hash=hashed_password,
                is_active=True,
            )

            await self.repository.create(user)

            # 6. Asignar el rol predeterminado
            user_role = UserRoleLink(
                user_id=user.id,
                role_id=default_role.id,
            )

            self.session.add(user_role)

            # 7. Confirmar ambas operaciones
            await self.session.commit()

            # 8. Devolver únicamente datos públicos
            return UserRead.model_validate(user)

        except IntegrityError as exc:
            await self.session.rollback()

            raise UserAlreadyExistsError(
                "El usuario o correo electrónico ya existe."
            ) from exc

        except Exception:
            await self.session.rollback()
            raise
        