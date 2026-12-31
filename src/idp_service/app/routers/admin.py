from typing import Annotated

from fastapi import (
    APIRouter,
    Depends,
    status,
)

from idp_service.app.dependencies.auth import (
    require_roles,
)

from idp_service.app.models.user import User


router = APIRouter(
    prefix="/api/v1/admin",
    tags=["Administration"],
)


@router.get(
    "/check",
    status_code=status.HTTP_200_OK,
    summary="Comprobar acceso de administrador",
)
async def check_admin(
    current_user: Annotated[
        User,
        Depends(require_roles("admin")),
    ],
):
    return {
        "message": "Acceso de administrador autorizado",
        "username": current_user.username,
    }