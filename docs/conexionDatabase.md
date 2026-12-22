# Conexión a base de datos Postgres

Ahora vamos a conseguir que nuestro IdP se conecte a PostgreSQL utilizando las credenciales almacenadas en Vault.

La idea es:

    1. FastAPI arranca.
    2. Nuestro servicio consulta Vault.
    3. Vault devuelve las credenciales de PostgreSQL.
    4. SQLModel utiliza esas credenciales para establecer la conexión.
    5. El IdP puede consultar y almacenar usuarios.

No guardaremos el usuario ni la contraseña de PostgreSQL en el archivo .env.

## 1. Organización de los secretos en Vault

1. Tu configuración de Vault

| Parámetro | Valor |
| --------- | ----- |
| Motor de secretos | KV v2 |
| Mount point | kv |
| Ruta del secreto | secret/dev/idp/database |
| API path | /v1/kv/data/secret/dev/idp/database |

Ojo: kv es el punto de montaje, mientras que secret/dev/idp/database es la ruta del secreto dentro de ese montaje.

Por tanto, no debemos utilizar secret como mount_point.

Fichro .env

## 2. Actualizar la clase VaultService

Archivo: src/idp_service/app/core/vault.py

## 3. Actualizar config.py

## 4. Crear la conexión a PostgreSQL

archivo: src/idp_service/app/db/session.py

### ¿Qué hace este código?
    1. Crea una instancia de VaultService.
    2. Recupera las credenciales de PostgreSQL.
    3. Construye la URL de conexión mediante URL.create().
    4. Crea un motor asíncrono.
    5. Proporciona sesiones de base de datos.

Una ventaja de URL.create() es que permite manejar correctamente contraseñas que contienen caracteres especiales.

Por ahora, las credenciales se recuperan cuando se importa este módulo. Más adelante podemos trasladar esta inicialización al ciclo de vida de FastAPI para gestionar mejor los errores de Vault y la renovación de credenciales.

## 6. Comprobar la conexión

Antes de crear los modelos de usuarios, vamos a verificar que PostgreSQL responde.

Crea este archivo: src/idp_service/app/db/test_connection.py

Desde: C:\desarrollo\python\servicios\idp-service

ejecuta:
``` powershell
uv run python -m idp_service.app.db.test_connection
```
