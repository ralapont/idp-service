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
