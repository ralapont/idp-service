from fastapi import FastAPI

from idp_service.app.core.config import settings
from idp_service.app.core.vault import VaultService

app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
)


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.get("/health/vault")
def vault_health():
    vault = VaultService()

    return {
        "vault_authenticated": vault.is_authenticated()
    }
