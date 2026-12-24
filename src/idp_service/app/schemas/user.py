from datetime import datetime
from uuid import UUID

from pydantic import EmailStr, Field
from sqlmodel import SQLModel


class UserCreate(SQLModel):
    """
    Esquema para registrar un nuevo usuario.
    """

    username: str = Field(
        min_length=3,
        max_length=100,
    )

    email: EmailStr

    password: str = Field(
        min_length=12,
        max_length=128,
    )


class UserRead(SQLModel):
    """
    Esquema para devolver información pública
    de un usuario.
    """

    id: UUID
    username: str
    email: EmailStr
    is_active: bool
    created_at: datetime


class UserUpdate(SQLModel):
    """
    Esquema para actualizar los datos
    de un usuario.
    """

    username: str | None = Field(
        default=None,
        min_length=3,
        max_length=100,
    )

    email: EmailStr | None = None

    