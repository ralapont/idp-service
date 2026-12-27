# Autenticación con Credenciales

Vamos a implementar AuthService para comprobar las credenciales de un usuario sin generar todavía ningún JWT.

En esta fase haremos únicamente tres cosas:

1. Buscar al usuario por su nombre.
2. Verificar su contraseña mediante Argon2.
3. Comprobar que su cuenta está activa.

Si todo es correcto, devolveremos sus datos públicos.

La documentación de FastAPI utiliza este mismo principio: recuperar el usuario y verificar la contraseña contra el hash almacenado.

## 1. Crear AuthService

Crea el archivo: src/idp_service/app/services/auth_service.py

**¿Por qué utilizamos un hash ficticio?**

Imagina dos situaciones:

* El usuario existe, pero introduce una contraseña incorrecta.
* El usuario no existe.

Si únicamente verificamos contraseñas cuando el usuario existe, el tiempo de respuesta podría revelar información sobre las cuentas registradas.

Por eso realizamos una verificación ficticia cuando el usuario no existe.

No elimina por completo las diferencias temporales, pero ayuda a reducirlas.

También utilizamos asyncio.to_thread() para evitar ejecutar directamente el cálculo de Argon2 en el bucle de eventos.

## 2. Actualizar services/init.py

Abre: src/idp_service/app/services/__init__.py

## 3. Crear una prueba real de autenticación

Antes de crear el endpoint HTTP, comprobaremos que AuthService funciona.

Crea: src/idp_service/app/scripts/test_auth_service.py

Este script consulta los usuarios existentes en PostgreSQL, pero no modifica ninguna tabla.

A continucacion desde la raiz del proyecto, ejecuta:

``` powershell

uv run python -m idp_service.app.scripts.test_auth_service
```

En el siguiente pantallazo podemos ver el comportamiento cuando introducimos un usuario incorrecto y cuando es correcto.

![Texto alternativo](imagenes/ostpSjZUO2.png)

## 2. Crear los esquemas de autenticación

Vamos a separar los esquemas de autenticación de los de usuarios.

Crea este archivo: src/idp_service/app/schemas/auth.py

**¿Qué representan?**

**LoginRequest** contiene las credenciales que recibiremos:

``` json

{
  "username": "rafael",
  "password": "MiClaveDePrueba123!"
}
```

**LoginResponse** define la respuesta cuando las credenciales son correctas:

``` json

{
  "authenticated": true,
  "user": {
    "id": "550e8400-e29b-41d4-a716-446655440000",
    "username": "rafael",
    "email": "rafael@example.com",
    "is_active": true,
    "created_at": "2026-12-18T19:30:00Z"
  }
}
```

Los datos son ilustrativos.

Observa que no devolvemos contraseñas ni hashes.

## 3. Crear routers/auth.py

Crea: src/idp_service/app/routers/auth.py

**¿Qué hace este endpoint?**

1. Recibe username y password.
2. Obtiene una sesión asíncrona de PostgreSQL.
3. Crea una instancia de AuthService.
4. Comprueba las credenciales.
5. Devuelve los datos públicos del usuario si son correctas.
6. Devuelve HTTP 401 si son incorrectas.

Utilizamos HTTPException para comunicar errores de autenticación al cliente.

Importante: esta respuesta no concede acceso a otros endpoints. Solo confirma que las credenciales son válidas.

## 3. Integrar el router en main.py

Abre: src/idp_service/app/main.py

Mantendremos los endpoints y routers que ya tenemos.

FastAPI permite organizar los endpoints en diferentes módulos mediante APIRouter e incorporarlos a la aplicación principal.

## 4. Comprobar las rutas

Desde PowerShell, en la raíz del proyecto:

``` powershell

uv run python -c "from idp_service.app.main import app; print(list(app.openapi()['paths'].keys()))"
```

Muestra esto: ['/api/v1/users', '/api/v1/auth/login', '/health', '/health/vault']

## 5. Probar el login

Arrancamos el servidor: uv run fastapi dev

En Swagger:

1. Abre POST /api/v1/auth/login.
2. Pulsa Try it out.
3. Introduce las credenciales de un usuario que hayas registrado anteriormente.

Introducimos:

``` json
usuario_swagger

{
  "username": "usuario_swagger",
  "password": "ClaveDePrueba123!"
}
```

Resultado esperado: credenciales correctas

![Texto alternativo](imagenes/dyHkUoQ9Uw.png)

Resultado esperado: contraseña incorrecta

![Texto alternativo](imagenes/ewjF4UDvnY.png)

