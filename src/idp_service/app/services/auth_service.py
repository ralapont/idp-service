import asyncio

from sqlmodel.ext.asyncio.session import AsyncSession

from idp_service.app.core.config import settings

from idp_service.app.core.security import (
    hash_password,
    verify_password,
)

from idp_service.app.repositories.user_repository import (
    UserRepository,
)

from idp_service.app.schemas.user import UserRead

from idp_service.app.schemas.token import TokenResponse

from idp_service.app.services.token_service import (
    TokenService,
)


class InvalidCredentialsError(Exception):
    """Credenciales incorrectas o cuenta deshabilitada."""


# Hash ficticio para usuarios inexistentes.
DUMMY_PASSWORD_HASH = hash_password(
    "dummy-password-not-used-for-login"
)


class AuthService:
    """
    Gestiona la autenticación de usuarios.

    Verifica credenciales y coordina
    la emisión de tokens JWT.
    """

    def __init__(self, session: AsyncSession):

        self.repository = UserRepository(session)

        self.token_service = TokenService()

    async def authenticate(
        self,
        username: str,
        password: str,
    ) -> UserRead:
        """
        Comprueba las credenciales del usuario.
        """

        user = await self.repository.get_by_username(
            username
        )

        if user is None:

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

        if not user.is_active:
            raise InvalidCredentialsError(
                "Credenciales incorrectas."
            )

        return UserRead.model_validate(user)

    async def login(
        self,
        username: str,
        password: str,
    ) -> TokenResponse:
        """
        Autentica al usuario y genera
        un access token JWT RS256.
        """

        # 1. Verificar credenciales
        user = await self.authenticate(
            username=username,
            password=password,
        )

        # 2. Generar JWT mediante Vault Transit
        access_token = (
            await self.token_service.create_access_token(
                user_id=user.id,
            )
        )

        # 3. Construir respuesta
        return TokenResponse(
            access_token=access_token,
            token_type="bearer",
            expires_in=(
                settings.jwt_access_token_expire_minutes * 60
            ),
        )
    