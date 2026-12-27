# Primer endpoint

Ahora podemos exponer esta funcionalidad mediante FastAPI.

Implementaremos: POST /api/v1/users

Este endpoint recibirá un UserCreate, llamará a UserService.register_user() y devolverá un UserRead.

También gestionaremos los errores:

* 201 Created: usuario registrado.
* 409 Conflict: usuario o correo ya existente.
* 422 Unprocessable Entity: datos inválidos.
* 503 Service Unavailable: falta el rol predeterminado o existe un problema de configuración.

El siguiente paso será crear routers/users.py e integrarlo en main.py, para registrar usuarios directamente desde Swagger.

FastAPI utiliza APIRouter para organizar los endpoints en diferentes módulos e incorporarlos posteriormente a la aplicación principal.

## 1. Crear el router de usuarios
   
Archivo routers/users.py

**¿Qué hace este código?**

**APIRouter**

Agrupa los endpoints relacionados con usuarios.

**Depends(get_session)**

FastAPI obtiene una sesión de base de datos utilizando nuestra función get_session().

Esta dependencia utiliza yield para proporcionar la sesión y cerrarla cuando corresponde.

**UserService**

Ejecuta la lógica que ya hemos probado:

1. Comprueba duplicados.
2. Busca el rol predeterminado.
3. Genera el hash Argon2.
4. Guarda el usuario.
5. Asigna el rol user.
6. Confirma la transacción.

**response_model=UserRead**

Controla qué información devuelve la API.

No incluimos la contraseña ni su hash en la respuesta.

## 2. Registrar el router

archivo: src/idp_service/app/routers/__init__.py

Puedes dejarlo vacío.

De momento importaremos el router directamente desde main.py.

## 3. Actualizar main.py

Abre: src/idp_service/app/main.py

## 4. Comprobar que FastAPI reconoce el router

Desde PowerShell, ejecuta:

``` powershell

uv run python -c "from idp_service.app.main import app; print([(route.path, list(route.methods)) for route in app.routes if hasattr(route, 'path') and hasattr(route, 'methods')])"
```

## 4. probarlo desde Swagger

### 1. Arrancar el servidor

``` powershell

uv run fastapi dev --entrypoint idp_service.app.main:app
```

Se deberia mostrar:

![Texto alternativo](imagenes/CgmL4cxGY5.png)

### 2. Abrir Swagger

En tu navegador: http://127.0.0.1:8000/docs

Deberías encontrar: Users → POST /api/v1/users

![Texto alternativo](imagenes/ESbgsZiIQx.png)

### 3. Registrar un usuario

Pulsa Try it out e introduce:

``` json

{
  "username": "usuario_swagger",
  "email": "usuario_swagger@example.com",
  "password": "ClaveDePrueba123!"
}
```

### 4. Resultado esperado

Deberías recibir: HTTP 201 Created

Con una respuesta similar a:

``` json

{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "username": "usuario_swagger",
  "email": "usuario_swagger@example.com",
  "is_active": true,
  "created_at": "2026-12-18T19:30:00Z"
}
```

![Texto alternativo](imagenes/8lmfx60EzJ.png)

### 5. Comprobar los duplicados


Si vuelves a ejecutar exactamente la misma petición, deberías obtener: HTTP 409 Conflict

``` json

{
  "detail": "El usuario o correo electrónico ya existe."
}
```


**Una observación**

En tu salida OpenAPI aparecen documentados los códigos 201 y 422, pero no el 409.

Esto no impide que el endpoint devuelva 409. Simplemente significa que todavía no lo hemos declarado explícitamente en la documentación de Swagger.

Podremos añadirlo después.

![Texto alternativo](imagenes/yKECqpi34G.png)




