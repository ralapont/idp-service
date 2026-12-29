from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):

    app_name: str
    app_env: str

    vault_addr: str
    vault_token: str

    vault_mount_point: str
    vault_secret_path: str

    jwt_algorithm: str
    jwt_access_token_expire_minutes: int

    jwt_issuer: str
    jwt_audience: str

    vault_transit_mount_point: str 
    vault_transit_key_name: str

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()