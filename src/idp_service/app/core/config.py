from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "idp-service"
    app_env: str = "dev"

    vault_addr: str
    vault_token: str

    vault_mount_point: str = "secret"
    vault_secret_path: str = "dev/idp"

    jwt_algorithm: str = "RS256"
    jwt_access_token_expire_minutes: int = 15

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore",
    )


settings = Settings()
