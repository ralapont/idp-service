from typing import TYPE_CHECKING
from uuid import UUID, uuid4

from sqlmodel import Field, Relationship, SQLModel

from idp_service.app.models.links import RolePermissionLink


if TYPE_CHECKING:
    from idp_service.app.models.role import Role


class Permission(SQLModel, table=True):

    __tablename__ = "permissions"

    id: UUID = Field(
        default_factory=uuid4,
        primary_key=True,
    )

    name: str = Field(
        unique=True,
        index=True,
        max_length=150,
    )

    description: str | None = Field(
        default=None,
        max_length=255,
    )

    roles: list["Role"] = Relationship(
        back_populates="permissions",
        link_model=RolePermissionLink,
    )