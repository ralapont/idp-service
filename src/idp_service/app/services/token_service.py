import asyncio
import base64
import json

from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

import jwt

from idp_service.app.core.config import settings
from idp_service.app.core.vault import VaultService


class TokenService:
    """
    Emite y verifica tokens JWT RS256.

    La clave privada permanece en Vault Transit.
    """

    ALGORITHM = "RS256"

    def __init__(self):
        self.vault = VaultService()

        self.transit = self.vault.client.secrets.transit

        self.mount_point = settings.vault_transit_mount_point
        self.key_name = settings.vault_transit_key_name

    @staticmethod
    def _base64url(data: bytes) -> str:
        return (
            base64.urlsafe_b64encode(data)
            .rstrip(b"=")
            .decode("ascii")
        )

    @staticmethod
    def _json_base64url(data: dict) -> str:
        serialized = json.dumps(
            data,
            separators=(",", ":"),
            ensure_ascii=False,
        ).encode("utf-8")

        return TokenService._base64url(serialized)

    def _read_key(self) -> dict:
        response = self.transit.read_key(
            name=self.key_name,
            mount_point=self.mount_point,
        )

        return response["data"]

    async def create_access_token(
        self,
        user_id: UUID,
    ) -> str:
        """
        Genera un JWT RS256 para un usuario.
        """

        now = datetime.now(timezone.utc)

        issued_at = int(now.timestamp())

        expires_at = int(
            (
                now + timedelta(
                    minutes=settings.jwt_access_token_expire_minutes
                )
            ).timestamp()
        )

        # Consultar versión actual de la clave
        key_data = await asyncio.to_thread(
            self._read_key
        )

        key_version = key_data["latest_version"]

        # Cabecera JWT
        header = {
            "alg": self.ALGORITHM,
            "typ": "JWT",
            "kid": f"{self.key_name}-v{key_version}",
        }

        # Payload JWT
        payload = {
            "sub": str(user_id),
            "iss": settings.jwt_issuer,
            "aud": settings.jwt_audience,
            "iat": issued_at,
            "nbf": issued_at,
            "exp": expires_at,
            "jti": str(uuid4()),
        }

        # Primera y segunda parte del JWT
        encoded_header = self._json_base64url(header)
        encoded_payload = self._json_base64url(payload)

        signing_input = (
            f"{encoded_header}.{encoded_payload}"
        )

        # Vault recibe los datos codificados en Base64
        vault_input = base64.b64encode(
            signing_input.encode("ascii")
        ).decode("ascii")

        # Solicitar firma RSA a Vault
        response = await asyncio.to_thread(
            self.transit.sign_data,
            name=self.key_name,
            hash_input=vault_input,
            hash_algorithm="sha2-256",
            signature_algorithm="pkcs1v15",
            prehashed=False,
            key_version=key_version,
            mount_point=self.mount_point,
        )

        vault_signature = response["data"]["signature"]

        # Formato: vault:v1:<firma_base64>
        parts = vault_signature.split(":", 2)

        if len(parts) != 3:
            raise RuntimeError(
                "Formato de firma inesperado de Vault."
            )

        signature_version = int(parts[1].removeprefix("v"))

        if signature_version != key_version:
            raise RuntimeError(
                "La versión de firma no coincide."
            )

        # Convertir firma Base64 a Base64URL
        raw_signature = base64.b64decode(
            parts[2],
            validate=True,
        )

        encoded_signature = self._base64url(
            raw_signature
        )

        return (
            f"{signing_input}.{encoded_signature}"
        )

    async def verify_access_token(
        self,
        token: str,
    ) -> dict:
        """
        Verifica la firma y las declaraciones JWT.
        """

        # La cabecera todavía no es confiable.
        unverified_header = jwt.get_unverified_header(token)

        if unverified_header.get("alg") != self.ALGORITHM:
            raise jwt.InvalidTokenError(
                "Algoritmo JWT no permitido."
            )

        kid = unverified_header.get("kid")

        prefix = f"{self.key_name}-v"

        if not isinstance(kid, str) or not kid.startswith(prefix):
            raise jwt.InvalidTokenError(
                "Identificador de clave desconocido."
            )

        version_text = kid[len(prefix):]

        if not version_text.isdecimal() or int(version_text) < 1:
            raise jwt.InvalidTokenError(
                "Versión de clave inválida."
            )

        key_version = int(version_text)

        # Recuperar la clave pública correspondiente
        key_data = await asyncio.to_thread(
            self._read_key
        )

        key_versions = key_data["keys"]

        version_data = key_versions.get(
            str(key_version)
        )

        if version_data is None:
            raise jwt.InvalidTokenError(
                "Versión de clave no disponible."
            )

        public_key = version_data["public_key"]

        # PyJWT verifica firma, emisor, audiencia y fechas
        return jwt.decode(
            token,
            public_key,
            algorithms=["RS256"],
            issuer=settings.jwt_issuer,
            audience=settings.jwt_audience,
            options={
                "require": [
                    "sub",
                    "iss",
                    "aud",
                    "iat",
                    "nbf",
                    "exp",
                    "jti",
                ],
            },
        )