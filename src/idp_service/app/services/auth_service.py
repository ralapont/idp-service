import asyncio

from sqlmodel.ext.asyncio.session import AsyncSession

from idp_service.app.core.security import (
    hash_password,
    verify_password,
)
from idp_service.app.repositories.user_repository import (
    UserRepository,
)
from idp_service.app.schemas.user import UserRead


class InvalidCredentialsError(Exception):
    """Credenciales incorrectas o cuenta no habilitada."""


class AuthService:
    """
    Servicio de autenticación.

    Comprueba las credenciales de un usuario
    sin generar todavía tokens JWT.
    """

    def __init__(self, session: AsyncSession):
        self.repository = UserRepository(session)

    async def authenticate(
        self,
        username: str,
        password: str,
    ) -> UserRead:

        # 1. Buscar usuario
        user = await self.repository.get_by_username(
            username
        )

        # 2. Verificar contraseña
        if user is None:
            # Ejecutamos una verificación ficticia para reducir
            # diferencias de tiempo entre usuario existente e inexistente.
            await asyncio.to_thread(
                verify_password,
                password,
                DUMMY_PASSWORD_HASH,
            )

            raise InvalidCredentialsError(
                "Credenciales incorrectas."
            )

        valid_password = await asyncio.to_thread(
            verify_password,
            password,
            user.password_hash,
        )

        if not valid_password:
            raise InvalidCredentialsError(
                "Credenciales incorrectas."
            )

        # 3. Comprobar estado de la cuenta
        if not user.is_active:
            raise InvalidCredentialsError(
                "Credenciales incorrectas."
            )

        # 4. Devolver únicamente información pública
        return UserRead.model_validate(user)


# Hash ficticio para usuarios inexistentes.
# Se genera una sola vez al importar el módulo.
DUMMY_PASSWORD_HASH = hash_password(
    "dummy-password-not-used-for-login"
)

