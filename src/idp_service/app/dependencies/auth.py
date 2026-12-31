from typing import Annotated
from uuid import UUID

import jwt

from collections.abc import Callable

from sqlmodel import select

from idp_service.app.models.role import Role
from idp_service.app.models.links import UserRoleLink

from fastapi import (
    Depends,
    HTTPException,
    status,
)

from fastapi.security import (
    HTTPAuthorizationCredentials,
    HTTPBearer,
)

from sqlmodel.ext.asyncio.session import AsyncSession

from idp_service.app.db.session import get_session

from idp_service.app.models.user import User

from idp_service.app.services.token_service import (
    TokenService,
)


bearer_scheme = HTTPBearer(
    auto_error=False,
)


async def get_current_user(
    credentials: Annotated[
        HTTPAuthorizationCredentials | None,
        Depends(bearer_scheme),
    ],
    session: Annotated[
        AsyncSession,
        Depends(get_session),
    ],
) -> User:
    """
    Verifica el JWT y recupera
    el usuario autenticado.
    """

    authentication_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="No se ha podido autenticar la petición.",
        headers={
            "WWW-Authenticate": "Bearer",
        },
    )

    # 1. Comprobar cabecera Authorization
    if (
        credentials is None
        or credentials.scheme.lower() != "bearer"
    ):
        raise authentication_error

    # 2. Verificar JWT
    token_service = TokenService()

    try:
        payload = await token_service.verify_access_token(
            credentials.credentials
        )

        # 3. Extraer UUID desde sub
        user_id = UUID(payload["sub"])

    except (jwt.InvalidTokenError, ValueError, KeyError):
        raise authentication_error from None

    # 4. Recuperar usuario desde PostgreSQL
    user = await session.get(
        User,
        user_id,
    )

    if user is None:
        raise authentication_error

    # 5. Comprobar estado de la cuenta
    if not user.is_active:
        raise authentication_error

    return user

def require_roles(
    *allowed_roles: str,
) -> Callable:
    """
    Dependencia que comprueba si el usuario
    tiene alguno de los roles permitidos.
    """

    if not allowed_roles:
        raise ValueError(
            "Debe indicarse al menos un rol."
        )

    async def check_roles(
        current_user: Annotated[
            User,
            Depends(get_current_user),
        ],
        session: Annotated[
            AsyncSession,
            Depends(get_session),
        ],
    ) -> User:

        statement = (
            select(Role.name)
            .join(
                UserRoleLink,
                UserRoleLink.role_id == Role.id,
            )
            .where(
                UserRoleLink.user_id == current_user.id
            )
        )

        result = await session.exec(statement)

        user_roles = set(result.all())

        if not user_roles.intersection(allowed_roles):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No tienes permisos para esta operación.",
            )

        return current_user

    return check_roles