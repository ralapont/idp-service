from fastapi import FastAPI

from idp_service.app.core.config import settings
from idp_service.app.core.vault import VaultService

from idp_service.app.routers.users import (
    router as users_router,
)

from idp_service.app.routers.auth import (
    router as auth_router,
)

from idp_service.app.routers.admin import (
    router as admin_router,
)

app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
)

# Registrar routers
app.include_router(users_router)
app.include_router(auth_router)
app.include_router(admin_router)

@app.get("/health")
async def health():
    return {"status": "ok"}


@app.get("/health/vault")
def vault_health():
    vault = VaultService()

    return {
        "vault_authenticated": vault.is_authenticated()
    }
