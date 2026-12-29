import asyncio

from uuid import uuid4

import jwt

from idp_service.app.services.token_service import (
    TokenService,
)


async def main() -> None:

    print("=== Prueba de TokenService RS256 ===")

    service = TokenService()

    # Usuario ficticio para probar únicamente los JWT
    user_id = uuid4()

    print(f"Usuario de prueba: {user_id}")

    # 1. Generar token
    token = await service.create_access_token(
        user_id=user_id,
    )

    print("\nJWT generado correctamente")

    # No mostramos el token completo en consola.
    print("Longitud del token:", len(token))

    # 2. Verificar token
    payload = await service.verify_access_token(
        token
    )

    assert payload["sub"] == str(user_id)

    print("\nVerificación correcta")
    print("Subject:", payload["sub"])
    print("Issuer:", payload["iss"])
    print("Audience:", payload["aud"])

    # 3. Alterar la firma
    parts = token.split(".")

    signature = parts[2]

    replacement = (
        "A" if signature[0] != "A" else "B"
    )

    modified_signature = (
        replacement + signature[1:]
    )

    modified_token = (
        f"{parts[0]}.{parts[1]}.{modified_signature}"
    )

    try:
        await service.verify_access_token(
            modified_token
        )

    except jwt.InvalidTokenError:
        print("\nToken modificado rechazado correctamente")

    else:
        raise AssertionError(
            "Se ha aceptado un token manipulado."
        )

    print("\nTodas las comprobaciones superadas")


if __name__ == "__main__":
    asyncio.run(main())