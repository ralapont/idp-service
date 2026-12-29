from pydantic import BaseModel, Field


class TokenResponse(BaseModel):
    access_token: str = Field(
        description="JWT firmado mediante RS256"
    )

    token_type: str = "bearer"

    expires_in: int = Field(
        description="Tiempo de validez del token en segundos"
    )
    