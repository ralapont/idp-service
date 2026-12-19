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

