import hvac

from idp_service.app.core.config import settings


class VaultService:

    def __init__(self):
        self.client = hvac.Client(
            url=settings.vault_addr,
            token=settings.vault_token,
        )

    def is_authenticated(self) -> bool:
        return self.client.is_authenticated()

    def get_secret(self, path: str) -> dict:

        response = (
            self.client.secrets.kv.v2.read_secret_version(
                path=path,
                mount_point=settings.vault_mount_point,
            )
        )

        return response["data"]["data"]

    def get_database_credentials(self) -> dict:

        return self.get_secret(
            settings.vault_secret_path
        )
        