from uuid import UUID

from sqlmodel import Field, SQLModel


class UserRoleLink(SQLModel, table=True):

    __tablename__ = "user_roles"

    user_id: UUID = Field(
        foreign_key="users.id",
        primary_key=True,
    )

    role_id: UUID = Field(
        foreign_key="roles.id",
        primary_key=True,
    )


class RolePermissionLink(SQLModel, table=True):

    __tablename__ = "role_permissions"

    role_id: UUID = Field(
        foreign_key="roles.id",
        primary_key=True,
    )

    permission_id: UUID = Field(
        foreign_key="permissions.id",
        primary_key=True,
    )