## 1. Arquitectura

| Componente | Responsabilidad  |
| ---------- | ---------------  |
| FastAPI (IdP) | Autenticar usuarios y emitir tokens |
| PostgreSQL |	Almacenar usuarios, roles y permisos |
| HashiCorp Vault |	Gestionar secretos y claves criptográficas |
| JWT con RS256 | Identificar usuarios ante otros microservicios |
| uv |	Gestionar Python, dependencias y entorno virtual |

La idea sería:

    1. Un usuario solicita autenticarse.
    2. El IdP consulta el usuario en PostgreSQL.
    3. Verifica su contraseña utilizando un hash seguro.
    4. Obtiene de Vault la clave necesaria para firmar.
    5. Genera un JWT firmado mediante RS256.
    6. Otros microservicios validan el JWT utilizando la clave pública.

Importante: Vault no almacenará las contraseñas de los usuarios, sino secretos de infraestructura y material criptográfico.

RS256 permite separar la clave privada de firma y la pública de verificación. Esta separación es especialmente útil cuando varios servicios deben validar tokens sin poder emitirlos.

## 2. Crear el proyecto con uv

Desde PowerShell:

```powershell
uv init idp-service --python 3.12
cd idp-service
```

Instalamos las dependencias:

```powershell
uv add "fastapi[standard]"
uv add pydantic-settings
uv add sqlmodel asyncpg alembic
uv add hvac
uv add "pyjwt[crypto]"
uv add "pwdlib[argon2]"
```

Estas bibliotecas nos permitirán trabajar con FastAPI, PostgreSQL, Vault, JWT y hashes de contraseñas.

Para las pruebas:

```powershell
uv add --dev pytest pytest-asyncio httpx ruff
```

## 3. Estructura del proyecto

Seria del siguiente modo:

```text
idp-service/
│
├── .env
├── .env.example
├── .gitignore
├── .python-version
├── pyproject.toml
├── uv.lock
│
├── app/
│   ├── __init__.py
│   ├── main.py
│   │
│   ├── core/
│   │   ├── __init__.py
│   │   ├── config.py
│   │   ├── security.py
│   │   └── vault.py
│   │
│   ├── db/
│   │   ├── __init__.py
│   │   └── session.py
│   │
│   ├── models/
│   │   └── user.py
│   │
│   ├── schemas/
│   │   ├── auth.py
│   │   └── user.py
│   │
│   ├── repositories/
│   │   └── user_repository.py
│   │
│   ├── services/
│   │   ├── auth_service.py
│   │   ├── token_service.py
│   │   └── user_service.py
│   │
│   └── routers/
│       ├── auth.py
│       └── users.py
│
└── tests/
    ├── test_auth.py
    └── test_vault.py
```

## 4. Configurar la conexión con Vault

Como FastAPI se ejecutará inicialmente fuera de Docker, utilizaremos el puerto publicado de Vault en el equipo anfitrión.
### Archivo .env

Dejamos VAULT_TOKEN sin valor para que introduzcas un token de desarrollo con permisos limitados. No uses el root token para el IdP.

El acceso HTTP solo debe utilizarse para pruebas locales; en otros entornos utilizaremos HTTPS y una autenticación apropiada para aplicaciones, como AppRole.

### app/core/config.py

### app/core/vault.py

Esta implementación utiliza la API KV v2 de Vault, que permite leer secretos almacenados en rutas.

Más adelante sustituiremos el token estático por AppRole y gestionaremos su renovación.

## 5. Crear la aplicación FastAPI

### Archivo app/main.py

El segundo endpoint es únicamente para desarrollo. En producción no expondremos públicamente el estado de autenticación con Vault.

## 6. Ejecutar el IdP

Desde PowerShell:

```powershell
uv run fastapi dev uv run fastapi dev src/idp_service/app/main.py
```

Se debe obtener:

![Texto alternativo](imagenes/j9q38yIxbD.png)

Y al acceder a Server Starter

![Texto alternativo](imagenes/1Q3lF6WB4B.png)

Si ejecutamos los dos endpoints obtendremos respuesta OK

# PostgreSQL + SQLModel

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

