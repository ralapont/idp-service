from typing import Annotated

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status,
)

from sqlmodel.ext.asyncio.session import AsyncSession

from idp_service.app.db.session import get_session

from idp_service.app.schemas.auth import (
    LoginRequest,
    LoginResponse,
)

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
    response_model=LoginResponse,
    status_code=status.HTTP_200_OK,
    summary="Comprobar credenciales de usuario",
    responses={
        401: {
            "description": "Credenciales incorrectas",
        },
    },
)
async def login(
    credentials: LoginRequest,
    session: Annotated[
        AsyncSession,
        Depends(get_session),
    ],
) -> LoginResponse:

    service = AuthService(session)

    try:
        user = await service.authenticate(
            username=credentials.username,
            password=credentials.password,
        )

        return LoginResponse(
            authenticated=True,
            user=user,
        )

    except InvalidCredentialsError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciales incorrectas.",
        ) from None
