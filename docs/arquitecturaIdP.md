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
