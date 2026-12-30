from typing import Annotated

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status,
)

from sqlmodel.ext.asyncio.session import AsyncSession

from idp_service.app.db.session import get_session

from idp_service.app.dependencies.auth import (
    get_current_user,
)

from idp_service.app.models.user import User

from idp_service.app.schemas.auth import LoginRequest

from idp_service.app.schemas.token import TokenResponse

from idp_service.app.schemas.user import UserRead

from idp_service.app.services.auth_service import (
    AuthService,
    InvalidCredentialsError,
)


router = APIRouter(
    prefix="/api/v1/auth",
    tags=["Authentication"],
)


@router.post(
    "/login",
    response_model=TokenResponse,
    status_code=status.HTTP_200_OK,
    summary="Autenticar usuario y emitir JWT",
    responses={
        401: {
            "description": "Credenciales incorrectas",
        },
        503: {
            "description": "Servicio de firma no disponible",
        },
    },
)
async def login(
    credentials: LoginRequest,
    session: Annotated[
        AsyncSession,
        Depends(get_session),
    ],
) -> TokenResponse:

    service = AuthService(session)

    try:
        return await service.login(
            username=credentials.username,
            password=credentials.password,
        )

    except InvalidCredentialsError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciales incorrectas.",
            headers={
                "WWW-Authenticate": "Bearer",
            },
        ) from None


@router.get(
    "/me",
    response_model=UserRead,
    status_code=status.HTTP_200_OK,
    summary="Obtener usuario autenticado",
    responses={
        401: {
            "description": "Token ausente, inválido o expirado",
        },
    },
)
async def get_me(
    current_user: Annotated[
        User,
        Depends(get_current_user),
    ],
) -> UserRead:
    """
    Devuelve los datos públicos
    del usuario autenticado.
    """

    return UserRead.model_validate(
        current_user
    )