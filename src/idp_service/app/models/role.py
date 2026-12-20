from typing import TYPE_CHECKING
from uuid import UUID, uuid4

from sqlmodel import Field, Relationship, SQLModel

from idp_service.app.models.links import (
    RolePermissionLink,
    UserRoleLink,
)


if TYPE_CHECKING:
    from idp_service.app.models.user import User
    from idp_service.app.models.permission import Permission


class Role(SQLModel, table=True):

    __tablename__ = "roles"

    id: UUID = Field(
        default_factory=uuid4,
        primary_key=True,
    )

    name: str = Field(
        unique=True,
        index=True,
        max_length=100,
    )

    description: str | None = Field(
        default=None,
        max_length=255,
    )

    users: list["User"] = Relationship(
        back_populates="roles",
        link_model=UserRoleLink,
    )

    permissions: list["Permission"] = Relationship(
        back_populates="roles",
        link_model=RolePermissionLink,
    )