from typing import Annotated

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status,
)

from sqlmodel.ext.asyncio.session import AsyncSession

from idp_service.app.db.session import get_session

from idp_service.app.schemas.user import (
    UserCreate,
    UserRead,
)

from idp_service.app.services.user_service import (
    UserService,
    UserAlreadyExistsError,
    DefaultRoleNotFoundError,
)


router = APIRouter(
    prefix="/api/v1/users",
    tags=["Users"],
)


@router.post(
    "",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar un nuevo usuario",
)
async def register_user(
    user_data: UserCreate,
    session: Annotated[
        AsyncSession,
        Depends(get_session),
    ],
) -> UserRead:

    service = UserService(session)

    try:
        return await service.register_user(user_data)

    except UserAlreadyExistsError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="El usuario o correo electrónico ya existe.",
        )

    except DefaultRoleNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="El registro de usuarios no está disponible.",
        )
        