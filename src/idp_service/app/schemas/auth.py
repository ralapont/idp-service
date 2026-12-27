from sqlmodel import SQLModel

from idp_service.app.schemas.user import UserRead


class LoginRequest(SQLModel):
    username: str
    password: str


class LoginResponse(SQLModel):
    authenticated: bool
    user: UserRead