# Primer endpoint protegido con JWT RS256

Ahora vamos a implementar nuestro primer endpoint protegido con JWT RS256:

GET /api/v1/auth/me

Ya hemos conseguido que el login genere tokens firmados mediante Vault Transit. Ahora vamos a utilizar esos tokens para identificar al usuario que realiza una petición.

Lo haremos respetando nuestra arquitectura modular y sin modificar lo que ya funciona.

## 1. ¿Cómo funcionará?

El proceso será:

1. El cliente envía un JWT mediante Authorization: Bearer <token>.
2. FastAPI extrae el token.
3. TokenService verifica la firma RS256 y las declaraciones del JWT.
4. Extraemos el UUID del usuario desde sub.
5. Consultamos PostgreSQL para comprobar que el usuario existe y está activo.
6. Devolvemos sus datos mediante UserRead.

Para ello utilizaremos HTTPBearer, que permite declarar autenticación mediante tokens Bearer en FastAPI y mostrar el esquema de seguridad en Swagger.

## 2. Crear una dependencia de autenticación

No vamos a introducir toda la lógica de verificación dentro del router.

Crearemos una dependencia reutilizable.

## 3. Crear dependencies/auth.py

Archivo: src/idp_service/app/dependencies/auth.py

**¿Por qué recuperamos el usuario desde PostgreSQL?**

Porque un JWT válido no garantiza que la cuenta siga activa.

Imagina que emitimos un token y, posteriormente, un administrador desactiva al usuario.

Si únicamente comprobásemos la firma del JWT, podríamos seguir aceptándolo hasta su expiración.

Al consultar PostgreSQL, podemos rechazar las peticiones de cuentas desactivadas.

También utilizamos un mensaje de error genérico para no revelar si el usuario existe o está desactivado.

## 4. Crear el endpoint GET /me

Ahora modificaremos nuestro router de autenticación.

Abre: src/idp_service/app/routers/auth.py

**¿Qué hemos cambiado?**

Hemos añadido únicamente: @router.get("/me")

Y la dependencia: Depends(get_current_user)

Toda la verificación se realiza antes de ejecutar el endpoint.

Esto permite reutilizar get_current_user en futuros endpoints protegidos.

## 5. Comprobar las rutas

Desde PowerShell, en la raíz del proyecto:

``` powershell

uv run python -c "from idp_service.app.main import app; print(list(app.openapi()['paths'].keys()))"
```

aparece:

``` plain text

/api/v1/users
/api/v1/auth/login
/api/v1/auth/me
/health
/health/vault
```

También podemos comprobar que /me requiere autenticación Bearer:

``` powershell

uv run python -c "from idp_service.app.main import app; print(app.openapi()['paths']['/api/v1/auth/me']['get']['security'])"
```

Deberíamos obtener una definición de seguridad similar a:

``` plain text

[{'HTTPBearer': []}]
```

## 8. Arrancar FastAPI

Ejecutamos: uv run fastapi dev

Abre la documentación de Swagger: http://127.0.0.1:8000/docs
Ahora deberías encontrar:

**Authentication**

* POST /api/v1/auth/login
* GET /api/v1/auth/me 🔒

## 9. Probar la autenticación

**Prueba A**: sin token
Abre: GET /api/v1/auth/me

Pulsa Try it out y después Execute, sin proporcionar ningún token.

Resultado esperado:

``` json

{
  "detail": "No se ha podido autenticar la petición."
}
```

**Prueba B**: con JWT válido

Primero ejecuta: POST /api/v1/auth/login

Introduce las credenciales de un usuario registrado.

La respuesta contendrá:

``` json

{
  "access_token": "eyJhbGciOiJSUzI1NiIsInR5cCI6IkpXVCIsImtpZCI6ImlkcC1qd3Qtc2lnbmluZy12MSJ9.eyJzdWIiOiI0OGUxNjkxOC0zY2NkLTQ3MjItOWIwNi0wYTA3MTI0NGNkZTgiLCJpc3MiOiJpZHAtc2VydmljZSIsImF1ZCI6ImFwaS1zZXJ2aWNlcyIsImlhdCI6MTc5ODY1NzY3MywibmJmIjoxNzk4NjU3NjczLCJleHAiOjE3OTg2NTg1NzMsImp0aSI6ImU2MDk3ZDQzLTY3NWMtNGMwYS1hYTUxLTNkN2FjZGNjMzJiMSJ9.ePj6iaGVZEMbo5A5nw_JuFl5iW5bYJz9jhSQ-y9z7wGe-RAU8OyI6sYSJoIMUf5uwskmrAAl45dQGZi_KB16kfRyQdAaohVs8oJjW-8aX3fUsHkngKmUuiTYrr6vUqz7eid9ARiSaTCAUr13m4cwoV9s9aCz19wacPwiXZev0RvCQ1Xf5KwQssNP3bP2P31PEyLFCJJ1GS6erW3I5TPTJK85k72oWjc6lbXQ-i1_-E-ZaM0izMd4VZ2QfLIk9UW6D2YZgwIsY19zZeQ9FpGfjBJa1gVHbGqcBu07qSHBWogBDqrPc7mzYDDpTGNEZ0I-cqEMudYk_uE2SVhqx6t2Qg",
  "token_type": "bearer",
  "expires_in": 900
}
```

Copia el valor completo de access_token.
Después:

1. Pulsa el botón Authorize de Swagger.
2. Introduce el JWT en el campo correspondiente.
3. Confirma con Authorize.
![Texto alternativo](imagenes/KPSCm1zpdF.png)
4. Ejecuta GET /api/v1/auth/me.

HTTP 200 OK

Con los datos públicos del usuario:

``` json
{
  "id": "48e16918-3ccd-4722-9b06-0a071244cde8",
  "username": "usuario_swagger",
  "email": "usuario_swagger@example.com",
  "is_active": true,
  "created_at": "2026-12-26T18:35:29.903209Z"
}
```
En el esquema HTTPBearer, normalmente debes introducir únicamente el token, sin escribir manualmente Bearer.

## 10. Comprobar un token manipulado

También podemos verificar que nuestro endpoint rechaza tokens cuya firma no sea válida.

Para ello, modifica un carácter de la firma de un JWT de prueba y vuelve a llamar a /me.

Resultado esperado:

HTTP 401 Unauthorized

``` json
{
  "detail": "No se ha podido autenticar la petición."
}
```

## 11. ¿Qué hemos conseguido?

Nuestro IdP tendrá ahora tres endpoints principales:

| Endpoint | Método | Función |
| -------- | ------ | ------- |
| /api/v1/users | POST | Registrar usuarios |
| /api/v1/auth/login | POST | Autenticar y emitir JWT |
| /api/v1/auth/me | GET | Identificar al usuario autenticado |

Y nuestro flujo de seguridad será:

# IdP - Diagrama de secuencia del flujo de seguridad

## 1. Descripción

Este documento representa el flujo de autenticación de nuestro
servicio de identidad (IdP), desarrollado con:

- FastAPI
- SQLModel y PostgreSQL 17
- Argon2
- HashiCorp Vault Transit
- JWT firmados con RS256

El flujo comprende:

**Registro → Login → JWT RS256 → Verificación → Usuario autenticado**

## 2. Diagrama de secuencia

```mermaid
sequenceDiagram
    autonumber

    actor Cliente
    participant API as FastAPI
    participant US as UserService
    participant AS as AuthService
    participant TS as TokenService
    participant DB as PostgreSQL
    participant VT as Vault Transit

    rect rgb(230, 245, 255)
        Note over Cliente,DB: FASE 1 - Registro de usuario

        Cliente->>API: POST /api/v1/users
        API->>US: register_user(UserCreate)

        US->>DB: Comprobar username y email
        DB-->>US: Resultado

        US->>DB: Consultar rol user
        DB-->>US: Rol predeterminado

        US->>US: Generar hash Argon2

        US->>DB: Guardar usuario y asignar rol
        DB-->>US: Transacción confirmada

        US-->>API: UserRead
        API-->>Cliente: HTTP 201 Created
    end

    rect rgb(235, 255, 235)
        Note over Cliente,VT: FASE 2 - Login y emisión JWT

        Cliente->>API: POST /api/v1/auth/login
        API->>AS: login(username, password)

        AS->>DB: Buscar usuario
        DB-->>AS: login(username, password)

        AS->>DB: Buscar usuario
        DB-->>AS: Usuario y hash Argon2

        AS->>AS: Verificar contraseña y estado

        alt Credenciales incorrectas
            AS-->>API: InvalidCredentialsError
            API-->>Cliente: HTTP 401 Unauthorized
        else Credenciales correctas
            AS->>TS: create_access_token(user_id)

            TS->>VT: Consultar versión de clave RSA
            VT-->>TS: Metadatos de clave

            TS->>TS: Construir header y payload JWT

            TS->>VT: Firmar con RSA SHA-256
            VT-->>TS: Firma digital

            TS->>TS: Construir JWT RS256

            TS-->>AS: access_token
            AS-->>API: TokenResponse

            API-->>Cliente: HTTP 200 + JWT Bearer
        end
    end

    rect rgb(255, 245, 225)
        Note over Cliente,VT: FASE 3 - Verificación del token

        Cliente->>API: GET /api/v1/auth/me
        Note right of Cliente: Authorization: Bearer JWT

        API->>TS: verify_access_token(token)

        TS->>VT: Consultar clave pública RSA
        VT-->>TS: Clave pública

        TS->>TS: Verificar firma RS256
        TS->>TS: Validar iss, aud, exp, nbf, iat

        alt Token inválido o caducado
            TS-->>API: InvalidTokenError
            API-->>Cliente: HTTP 401 Unauthorized
        else Token válido
            TS-->>API: Payload verificado

            API->>DB: Buscar usuario por sub
            DB-->>API: Usuario

            alt Usuario inexistente o inactivo
                API-->>Cliente: HTTP 401 Unauthorized
            else Usuario activo
                API-->>Cliente: HTTP 200 + UserRead
            end
        end
    end
```

## 3. Responsabilidades

| Componente | Responsabilidad |
|---|---|
| FastAPI | Recibir peticiones HTTP |
| UserService | Registrar usuarios y asignar roles |
| AuthService | Validar credenciales y coordinar login |
| TokenService | Emitir y verificar JWT RS256 |
| PostgreSQL | Almacenar usuarios, roles y permisos |
| Argon2 | Generar y verificar hashes de contraseñas |
| Vault Transit | Firmar JWT y proteger la clave privada |

## 4. Seguridad

### Contraseñas

Las contraseñas nunca se almacenan en texto claro.

Durante el registro se genera un hash mediante Argon2.

Durante el login se verifica la contraseña contra el hash almacenado.

### JWT RS256

Los tokens contienen las siguientes declaraciones:

- `sub`: identificador del usuario.
- `iss`: emisor del token.
- `aud`: destinatario.
- `iat`: fecha de emisión.
- `nbf`: inicio de validez.
- `exp`: expiración.
- `jti`: identificador único.

La clave privada RSA permanece protegida en Vault Transit.

### Validación

El endpoint `/api/v1/auth/me` comprueba:

1. Presencia del token Bearer.
2. Firma criptográfica RS256.
3. Emisor y audiencia.
4. Expiración y fechas de validez.
5. Existencia del usuario.
6. Estado activo de la cuenta.

## 5. Próxima fase

Implementar autorización basada en roles (RBAC).

La dependencia `require_roles()` permitirá proteger endpoints
según los roles almacenados en PostgreSQL.

Ejemplo:

`Depends(require_roles("admin"))`

Esta funcionalidad se documentará por separado.        
Una consideración importante

Esta implementación es una primera versión funcional.

Antes de producción tendremos que añadir controles como limitación de intentos, gestión de revocación, manejo explícito de fallos de Vault y una estrategia para publicar y rotar claves públicas.

