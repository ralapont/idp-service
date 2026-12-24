# Repositorio de Usuarios

La gestión de usuarios tendra tres componentes.

### A. Esquemas de usuarios

Crearemos: src/idp_service/app/schemas/user.py

Con tres esquemas:

* UserCreate: datos necesarios para registrar un usuario.
* UserRead: información que podemos devolver al cliente.
* UserUpdate: datos que pueden modificarse.

Importante: nunca devolveremos password_hash en las respuestas de la API.

SQLModel permite separar los modelos de base de datos de los modelos utilizados para validar y devolver información mediante FastAPI.

### B. Repositorio de usuarios

Crearemos: src/idp_service/app/repositories/user_repository.py

Su responsabilidad será comunicarse con PostgreSQL.

``` python

async def get_by_id(...)
async def get_by_username(...)
async def get_by_email(...)
async def create(...)
async def update(...)

```

Aquí utilizaremos las sesiones asíncronas que ya tenemos configuradas.

### C. Servicio de usuarios

Crearemos: src/idp_service/app/services/user_service.py

Este componente contendrá la lógica de negocio:

1. Comprobar si existe el usuario.
2. Comprobar si el correo ya está registrado.
3. Validar los datos.
4. Generar el hash de la contraseña con Argon2.
5. Guardar el usuario mediante el repositorio.
6. Devolver una representación segura del usuario.

Para las contraseñas utilizaremos pwdlib con Argon2, como recomienda la documentación de seguridad de FastAPI.

## 1. Primer endpoint

Una vez implementados esos componentes, crearemos:

<table>
  <thead>
    <tr>
      <th>verbo</th>
      <th>endpoint</th>
      <th>request</th>
      <th>respuesta</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td><code>POST</code></td>
      <td><code>/api/v1/users</code></td>
      <td><pre><code>{
  "username": "rafael",
  "email": "rafael@example.com",
  "password": "UnaContraseñaSegura"
}</code></pre>
    </td>
    <td><pre><code>{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "username": "rafael",
  "email": "rafael@example.com",
  "is_active": true
}</code></pre>
    </td>
    </tr>
  </tbody>
</table>

Los datos son ilustrativos.

En esta primera fase, el endpoint de registro sería para pruebas locales. Antes de exponerlo, tendremos que decidir quién puede crear cuentas y aplicar los controles de acceso correspondientes.

## 2. Después implementaremos la autenticación

Cuando podamos registrar y consultar usuarios, construiremos:

| Endpoint | Función |
| -------- | ------- |
| POST /api/v1/auth/login |	Autenticar al usuario |
| POST /api/v1/auth/refresh | Renovar tokens |
| POST /api/v1/auth/logout | Cerrar sesión o revocar credenciales |
| GET /api/v1/auth/me | Consultar el usuario autenticado |
| GET /.well-known/jwks.json | Publicar las claves públicas para verificar JWT |

Para los JWT utilizaremos RS256, manteniendo el material privado de firma protegido mediante Vault.

## 3. Implementación de los schemas

Tendremos tres esquemas:

| Esquema |	Responsabilidad |
| ------- |	--------------- |
| UserCreate | Registrar nuevos usuarios |
| UserRead | Devolver información pública |
| UserUpdate | Modificar datos de usuarios |

Es importante distinguir los esquemas de la API del modelo User que ya tenemos en models/user.py.

* Modelo User: representa la tabla users de PostgreSQL.
* Esquemas: definen los datos que entran y salen de FastAPI.

Fichero: src/idp_service/app/schemas/user.py

¿Por qué estos campos?

* UserCreate

Recibe la contraseña original para que el servicio pueda generar su hash.

La contraseña nunca se almacenará directamente en PostgreSQL.

* UserRead

Devuelve información del usuario, pero excluye: password_hash

Esto es fundamental para evitar exponer información sensible.

* UserUpdate

Permite modificar el nombre de usuario o el correo electrónico.

Por ahora, dejamos el cambio de contraseña fuera de este esquema. Más adelante crearemos un procedimiento específico que compruebe las credenciales y genere un nuevo hash.

## 4. Instalar la validación de correos

Como utilizamos EmailStr, necesitamos su dependencia correspondiente.

Desde PowerShell, en la raíz del proyecto:

``` powershell

    uv add email-validator

```

## 5. Registrar los esquemas

Abre: src/idp_service/app/schemas/__init__.py y introduce

``` python

from idp_service.app.schemas.user import (
    UserCreate,
    UserRead,
    UserUpdate,
)

__all__ = [
    "UserCreate",
    "UserRead",
    "UserUpdate",
]
```

## 6. Comprobar que funcionan

``` powershell

uv run python -c "from idp_service.app.schemas import UserCreate, UserRead, UserUpdate; print('Esquemas importados correctamente')"
```

También podemos probar UserCreate:

``` powershell

uv run python -c "from idp_service.app.schemas import UserCreate; u = UserCreate(username='rafael', email='rafael@example.com', password='UnaClaveDePrueba123!'); print(u.model_dump(exclude={'password'}))"
```

El siguiente grafico muestra su ejecución

![Texto alternativo](imagenes/MH3aSDGxUW.png)

## 7. Crear user_repository.py

Ruta: src/idp_service/app/repositories/user_repository.py

Fíjate en que no utilizamos commit() dentro del repositorio.

En su lugar:

``` python
await self.session.flush()
```

Porque más adelante, al registrar un usuario, necesitaremos realizar varias operaciones:

1. Crear el usuario.
2. Buscar el rol predeterminado.
3. Asignar el rol.
4. Confirmar todos los cambios.

Queremos que esas operaciones formen una única transacción.

Si alguna falla, podremos ejecutar rollback() y evitar que el usuario quede creado sin su rol.

## 8. ¿Qué hace cada método?

| Método | Función |
| ------ | ------- |
| get_by_id() |	Buscar usuario por UUID |
| get_by_username() |	Buscar usuario por nombre |
| get_by_email() |	Buscar usuario por correo |
| create() |	Añadir usuario |
| update() |	Actualizar usuario |
| delete() |	Eliminar usuario |

Ejemplo: buscar por nombre

``` python

statement = select(User).where(
    User.username == username
)

```

Construye una consulta equivalente a:

``` sql

SELECT *
FROM users
WHERE username = 'rafael';
```

Después:

``` python

result = await self.session.exec(statement)
```

Ejecuta la consulta de forma asíncrona.

``` python

return result.first()
```

Devuelve el primer usuario encontrado o None.

## 9. Crear __init__.py

En: src/idp_service/app/repositories/__init__.py

Así podremos importar el repositorio mediante:

``` python

from idp_service.app.repositories import UserRepository
```

## 9. Comprobar que funciona la importación

Desde PowerShell, en la raíz del proyecto:

``` powershell

uv run python -c "from idp_service.app.repositories import UserRepository; print('UserRepository importado correctamente')"
```

Deberías obtener: UserRepository importado correctamente

## 10. Probar una consulta real a PostgreSQL

Vamos a crear una prueba sencilla, sin insertar ni modificar registros.

Desde PowerShell:

``` powershell

uv run python -m idp_service.app.repositories.test_user_repository
```

Como todavía no hemos registrado usuarios, lo normal será obtener:
Usuario no encontrado

Eso sería un resultado correcto, porque demostraría que el repositorio puede consultar la tabla users.

Si aparece un error, lo revisaremos antes de continuar.

## 11. Crear UserService

Ahora vamos a implementar: src/idp_service/app/services/user_service.py

Este componente se encargará de la lógica de negocio, separándola del acceso a PostgreSQL.

¿Qué funcionalidades tendrá?

1. Registrar usuarios: comprobar que no existen previamente.
2. Validar duplicados: evitar nombres de usuario y correos repetidos.
3. Proteger contraseñas: generar hashes mediante Argon2.
4. Asignar el rol user: automáticamente al registrar una cuenta.
5. Gestionar transacciones: confirmar los cambios o revertirlos si ocurre un error.

Hay un detalle importante: todavía no hemos creado los registros de roles en PostgreSQL.

Antes de implementar el registro, tendremos que preparar el rol predeterminado user, que después asignaremos a los nuevos usuarios.

Avancemos en este orden:

**Paso 1**: Crear el rol inicial user.

**Paso 2**: Implementar UserService con Argon2.

**Paso 3**: Probar la creación de un usuario y su asignación de rol.

**Paso 4**: Crear el endpoint POST /api/v1/users.

Así podremos comprobar cada componente antes de continuar con la autenticación JWT.

### Crear el rol inicial user

Ahora vamos a crear el rol predeterminado user en PostgreSQL, utilizando SQLModel y la conexión asíncrona que ya tenemos funcionando.

Este rol se asignará automáticamente a los usuarios cuando implementemos el registro en UserService.

Crearemos un pequeño script de inicialización, en lugar de insertar el rol manualmente desde pgAdmin. Así podremos reproducir la configuración en otros entornos.

Archivo: src/idp_service/app/scripts/seed_roles.py

¿Qué hace este código?

1. Abre una sesión asíncrona con PostgreSQL.
2. Busca un rol cuyo nombre sea user.
3. Si existe, muestra su identificador y no modifica nada.
4. Si no existe, crea el rol.
5. Confirma la transacción mediante commit().
6. Cierra correctamente los recursos de conexión.

La restricción de unicidad de Role.name también evita que se creen dos roles con el mismo nombre.

**Ejecutar el script**

Desde PowerShell, en la raíz del proyecto:

``` powershell

uv run python -m idp_service.app.scripts.seed_roles
```

Se mostrara el mensaje:
Rol 'user' creado correctamente.
ID: 12ec7a43-c838-4fc4-b9d9-c8214b890527

**Comprobar que no se duplica**

Vuelve a ejecutar exactamente el mismo comando
Mostrara el mensaje:
El rol 'user' ya existe.
ID: 12ec7a43-c838-4fc4-b9d9-c8214b890527

**Comprobarlo desde pgAdmin**

Encontrar el registro user.

![Texto alternativo](imagenes/tPeY1ddmRR.png)

**Una consideración importante sobre los permisos**

De momento, el rol user no tendrá permisos asociados.

Esto es intencionado.

Primero estamos creando la estructura básica de identidad. Posteriormente definiremos permisos como:

profile:read
profile:update

Y los relacionaremos con el rol mediante la tabla role_permissions.

Así podremos controlar exactamente qué operaciones puede realizar cada usuario.

### Implementar UserService con Argon2

Ahora llegamos a una parte importante de nuestro IdP: registrar usuarios de forma segura utilizando Argon2 y asignarles automáticamente el roluser.

Vamos a mantener la arquitectura que hemos construido:

* Repository: consultas y operaciones con PostgreSQL.
* Service: reglas de negocio.
* SQLModel: modelos de persistencia.
* Argon2: protección de contraseñas.
* Vault: credenciales de infraestructura.

Y, como acordamos, UserAdminCreate lo dejamos para más adelante.

### Instalar Argon2

Utilizaremos pwdlib, que permite generar y verificar hashes de contraseñas mediante Argon2, siguiendo la recomendación de FastAPI.

``` powershell

uv add "pwdlib[argon2]"

```

### Crear el módulo de seguridad

Archivo: src/idp_service/app/core/security.py

**¿Por qué dos funciones?**

hash_password() se utilizará durante el registro.

verify_password() se utilizará posteriormente durante el login.

La contraseña original nunca se almacenará en PostgreSQL.

## Crear UserService

Crea: src/idp_service/app/services/user_service.py

A. Validamos usuarios duplicados

Antes de crear un usuario, comprobamos:

``` python

await self.repository.get_by_username(...)
await self.repository.get_by_email(...)

```

Si alguno existe, detenemos el registro.

Además, PostgreSQL mantiene sus restricciones de unicidad. Esto es importante porque dos solicitudes podrían intentar registrar simultáneamente el mismo usuario.

B. Buscamos el rol user

``` python

statement = select(Role).where(
    Role.name == "user"
)

```

Este rol es el que creamos anteriormente mediante seed_roles.py.

Si no existe, el registro falla. No queremos crear cuentas sin su rol predeterminado.

C. Generamos el hash con Argon2

``` python

hashed_password = await asyncio.to_thread(
    hash_password,
    data.password,
)

```

Utilizamos asyncio.to_thread() para ejecutar el cálculo del hash fuera del hilo principal del bucle de eventos.

Esto resulta conveniente porque el cálculo criptográfico consume recursos.

D. Creamos usuario y relación

Primero:

``` python

await self.repository.create(user)
```

Despues:

``` python

user_role = UserRoleLink(
    user_id=user.id,
    role_id=default_role.id,
)
```

Así relacionamos al usuario con el rol predeterminado.

E. Una única transacción

Observar que:
``` python

await self.session.commit()
```

Solo confirmamos cuando se han preparado las dos operaciones.

Si se produce un error, ejecutamos:
``` python

await self.session.rollback()
```

### Registrar UserService

Abre: src/idp_service/app/services/__init__.py

### Comprobar las importaciones

``` powershell

uv run python -c "from idp_service.app.services import UserService; print('UserService importado correctamente')"
```

Mostrara un mensaje: UserService importado correctamente

### Probar Argon2 independientemente

Antes de registrar usuarios, comprobemos que funciona el hashing.

``` powershell

uv run python -c "from idp_service.app.core.security import hash_password, verify_password; h = hash_password('ClaveDePrueba123!'); print('Hash Argon2:', h.startswith('$argon2')); print('Verificación correcta:', verify_password('ClaveDePrueba123!', h)); print('Contraseña incorrecta:', verify_password('OtraClave123!', h))"
```

Se debe mostrar los mensajes:
``` text
Hash Argon2: True
Verificación correcta: True
Contraseña incorrecta: False
```

### Crear el archivo de prueba

Vamos a utilizar nuestra carpeta scripts, donde ya tenemos seed_roles.py.

Crea: src/idp_service/app/scripts/test_register_user.py

Para evitar guardar contraseñas en el código, vamos a introducir la contraseña desde la consola.
También generaremos un nombre de usuario de prueba único para evitar conflictos al repetir la ejecución.

**¿Qué hace esta prueba?**

**Primera parte**: crea un usuario utilizando UserService.

**Segunda parte**: abre otra sesión para comprobar los datos persistidos.

Esto es importante porque no queremos comprobar únicamente el objeto Python que acabamos de crear, sino que los datos realmente se han guardado en PostgreSQL.

Utilizamos AsyncSession para realizar las operaciones asíncronas y select() para consultar las relaciones.

**Ejecutar la prueba**

Ejecuta:

``` powershell

uv run python -m idp_service.app.scripts.test_register_user
```

Debe aparecer el mensaje:
``` texto
Usuario registrado correctamente
ID: 56b11304-c45a-4fa7-9adc-4bb1f1a13d09
Username: test_4b06732a
Email: test_4b06732a@example.com

Hash Argon2 verificado correctamente
Roles asignados: ['user']

Todas las comprobaciones superadas

```

Y en base de datos obtenemos

![Texto alternativo](imagenes/uuByjeu5gw.png)

