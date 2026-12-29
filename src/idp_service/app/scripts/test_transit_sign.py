import base64

from idp_service.app.core.vault import VaultService


TRANSIT_MOUNT = "transit"
KEY_NAME = "idp-jwt-signing"


def to_base64(data: bytes) -> str:
    return base64.b64encode(data).decode("ascii")


def main() -> None:

    print("=== Prueba de Vault Transit RSA ===")

    vault = VaultService()

    # 1. Comprobar autenticación
    if not vault.is_authenticated():
        raise RuntimeError(
            "No se ha podido autenticar con Vault."
        )

    print("Autenticación con Vault: OK")

    transit = vault.client.secrets.transit

    # 2. Consultar la clave
    key_response = transit.read_key(
        name=KEY_NAME,
        mount_point=TRANSIT_MOUNT,
    )

    key_data = key_response["data"]

    print(f"Clave: {key_data['name']}")
    print(f"Tipo: {key_data['type']}")
    print(f"Versión: {key_data['latest_version']}")

    if key_data["type"] != "rsa-2048":
        raise RuntimeError(
            "La clave no es del tipo rsa-2048."
        )

    # 3. Preparar el mensaje
    message = b"Prueba de firma RSA desde nuestro IdP"

    encoded_message = to_base64(message)

    # 4. Firmar mediante Vault Transit
    signed_response = transit.sign_data(
        name=KEY_NAME,
        hash_input=encoded_message,
        hash_algorithm="sha2-256",
        signature_algorithm="pkcs1v15",
        prehashed=False,
        mount_point=TRANSIT_MOUNT,
    )

    signature = signed_response["data"]["signature"]

    print("\nFirma generada correctamente")
    print(f"Identificador: {signature.split(':')[1]}")

    # 5. Verificar firma correcta
    verification = transit.verify_signed_data(
        name=KEY_NAME,
        hash_input=encoded_message,
        signature=signature,
        hash_algorithm="sha2-256",
        signature_algorithm="pkcs1v15",
        prehashed=False,
        mount_point=TRANSIT_MOUNT,
    )

    valid = verification["data"]["valid"]

    print(f"Firma válida: {valid}")

    assert valid is True, (
        "Vault no ha podido verificar la firma."
    )

    # 6. Modificar el mensaje
    modified_message = (
        b"Prueba de firma RSA desde otro servicio"
    )

    modified_encoded = to_base64(modified_message)

    # 7. Verificar la firma con el mensaje modificado
    verification_modified = transit.verify_signed_data(
        name=KEY_NAME,
        hash_input=modified_encoded,
        signature=signature,
        hash_algorithm="sha2-256",
        signature_algorithm="pkcs1v15",
        prehashed=False,
        mount_point=TRANSIT_MOUNT,
    )

    modified_valid = verification_modified["data"]["valid"]

    print(f"Firma con mensaje modificado: {modified_valid}")

    assert modified_valid is False, (
        "La firma modificada debería ser inválida."
    )

    print("\nTodas las comprobaciones superadas")


if __name__ == "__main__":
    main()