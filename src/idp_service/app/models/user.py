from datetime import datetime, timezone
from typing import TYPE_CHECKING
from uuid import UUID, uuid4

from sqlalchemy import DateTime
from sqlmodel import Field, Relationship, SQLModel

from idp_service.app.models.links import UserRoleLink


if TYPE_CHECKING:
    from idp_service.app.models.role import Role


class User(SQLModel, table=True):

    __tablename__ = "users"

    id: UUID = Field(
        default_factory=uuid4,
        primary_key=True,
    )

    username: str = Field(
        unique=True,
        index=True,
        max_length=100,
    )

    email: str = Field(
        unique=True,
        index=True,
        max_length=255,
    )

    password_hash: str = Field(
        max_length=255,
    )

    is_active: bool = Field(
        default=True,
    )

    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        sa_type=DateTime(timezone=True),
    )

    roles: list["Role"] = Relationship(
        back_populates="users",
        link_model=UserRoleLink,
    )