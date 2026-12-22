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
