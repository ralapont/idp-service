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

# Modelos de identidad

Ahora vamos a construir la estructura de datos de nuestro IdP.

Mi propuesta es comenzar con tres entidades:

#### 1. User

Representará a los usuarios que podrán autenticarse.

Campos iniciales:

* id: UUID.
* username: identificador único.
* email: correo electrónico.
* password_hash: contraseña protegida mediante Argon2.
* is_active: estado del usuario.
* created_at: fecha de creación.

#### 2. Role

Representará los roles del sistema.

Por ejemplo:

* admin
* user
* auditor

#### 3. Permission

Representará los permisos que posteriormente podrán utilizar los microservicios.

Por ejemplo:

* users:read
* users:write
* users:delete

### Relaciones

Utilizaremos relaciones muchos a muchos:

* Un usuario puede tener varios roles.
* Un rol puede pertenecer a varios usuarios.
* Un rol puede tener varios permisos.
* Un permiso puede pertenecer a varios roles.

Para ello necesitaremos dos tablas intermedias:

* user_roles
* role_permissions


### Orden de implementación

Te propongo avanzar así:

1. Crear los modelos con SQLModel.
2. Configurar Alembic.
3. Generar nuestra primera migración.
4. Crear las tablas en PostgreSQL.
5. Comprobarlas desde pgAdmin.
6. Implementar el repositorio de usuarios.
7. Implementar el servicio de autenticación.
8. Incorporar JWT RS256 con Vault.

## 2. Tablas intermedias

Empezaremos por las relaciones para evitar problemas de importación circular.

Archivo: src/idp_service/app/models/links.py

## 3. Modelo User

Archivo: src/idp_service/app/models/user.py

| Campo | Función |
| ----- | ------- |
| id |	Identificador UUID |
| username | Nombre de usuario único |
| email | Correo electrónico único |
| password_hash	| Hash de la contraseña |
| is_active | Indica si el usuario está habilitado |
| created_at | Fecha de creación en UTC |
| roles | Roles asignados al usuario |

Utilizamos UUID como identificador y fechas con información de zona horaria. SQLModel ofrece soporte para ambos tipos.

Importante: password_hash almacenará el resultado de Argon2, nunca la contraseña original.

## 4. Modelo Role

Archivo: src/idp_service/app/models/role.py

Un rol agrupará permisos.

Por ejemplo, podríamos definir:

* admin: administración.
* user: usuario estándar.
* auditor: consultas y auditoría.

Estos son ejemplos de roles que podremos crear posteriormente.

## 5. Modelo Permission

Archivo: src/idp_service/app/models/permission.py

Un permiso representa una acción autorizada.

Por ejemplo:

```
1. users:read
2. users:create
3. users:update
4. users:delete
```

Posteriormente, los microservicios podrán utilizar estos permisos para controlar el acceso a sus endpoints.

## 6. Registrar los modelos

Este paso es importante.

Archivo: src/idp_service/app/models/__init__.py

## 7. Comprobar que los modelos funcionan

Desde PowerShell, situado en: C:\desarrollo\python\servicios\idp-service

Ejecuta:

``` powershell

uv run python -c "from idp_service.app.models import User, Role, Permission; print('Modelos importados correctamente')"

```

Ejecuta:

``` powershell

uv run python -c "from sqlmodel import SQLModel; import idp_service.app.models; print(list(SQLModel.metadata.tables.keys()))"

```

## 1. Inicializar Alembic

Ejecuta:

``` powershell

uv run alembic init -t async alembic

```
Utilizamos -t async porque nuestro IdP utiliza SQLAlchemy con asyncpg.

Alembic proporciona una plantilla específica para motores asíncronos.

Se creará esta estructura:

```

idp-service/
│
├── alembic.ini
│
├── alembic/
│   ├── env.py
│   ├── README
│   ├── script.py.mako
│   └── versions/
│
├── src/
│   └── idp_service/
│       └── app/
│           ├── core/
│           ├── db/
│           └── models/
│
├── pyproject.toml
└── uv.lock

```

Importante: si ya existe una configuración de Alembic, no vuelvas a inicializarla. En ese caso, continúa con el siguiente apartado.

## 3. Configurar alembic.ini

Abre el archivo:

alembic.ini

Busca la sección: [alembic]
Comprueba que contiene:
    script_location = %(here)s/alembic
Ahora localiza:
    sqlalchemy.url = driver://user:pass@localhost/dbname

Dejalo asi: sqlalchemy.url =

## 4. Configurar alembic/env.py

Este es el paso más importante.

Vamos a conectar Alembic con:

1. Nuestros modelos SQLModel.
2. El motor asíncrono de SQLAlchemy.
3. Las credenciales almacenadas en Vault.

Abre:

alembic/env.py

¿Qué hace este archivo?

1. Primero, importa nuestros modelos:
    Esto permite que SQLModel registre las cinco tablas.
2. Segundo, obtiene los metadatos:    
    target_metadata = SQLModel.metadata. Alembic utiliza estos metadatos para comparar los modelos con las tablas existentes en PostgreSQL.

3. Tercero, reutiliza:    
    from idp_service.app.db.session import get_database_url
    Esta función ya obtiene las credenciales desde Vault.

## 6. Generar la primera migración

Ahora ejecuta:

``` powershell

uv run alembic revision --autogenerate -m "initial_identity_schema"
```

Esto produce la salida

![Texto alternativo](imagenes/AybpihSBTt.png)

Se ha creado el archivo: alembic/versions/22dd9dec42f2_initial_identity_schema.py

Alembic ha detectado:

Alembic comparará nuestros modelos con PostgreSQL y generará un archivo de migración.

Como todavía no hemos creado las tablas del IdP, esperamos encontrar operaciones para crear:

users
roles
permissions
user_roles
role_permissions

También se generarán las claves primarias, las claves foráneas y los índices correspondientes.

¿Dónde estará la migración?

```
alembic/
└── versions/
    └── <revision>_initial_identity_schema.py

```

El identificador de revisión lo genera Alembic.

Antes de aplicarla, abre el archivo y revisa las operaciones upgrade() y downgrade(). Las migraciones autogeneradas deben revisarse antes de ejecutarse.

## 7. Aplicar la migración

``` powershell

uv run alembic upgrade head
```

Este comando aplicará las migraciones pendientes.

Después comprueba la revisión actual:

``` powershell

uv run alembic current
```

Debería mostrar el identificador de la migración aplicada, seguido de (head).

## 8. Comprobar el resultado

Ejecuta:

``` powershell

uv run alembic current
```

Después podemos comprobar las tablas:

``` powershell

docker exec -it postgres17 psql -U idp_user -d idp_db
```

Dentro de PostgreSQL: \dt

![Texto alternativo](imagenes/f4Tajqn7he.png)

la base de datos quedaria:

![Texto alternativo](imagenes/QivlU3pRj4.png)


