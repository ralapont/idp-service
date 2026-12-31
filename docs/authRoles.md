# Autorización mediante roles

## 1. ¿Qué vamos a implementar?

Vamos a distinguir dos conceptos:

* Autenticación: ¿quién eres?
* Autorización: ¿qué puedes hacer?

Nuestro endpoint /me ya resuelve la primera cuestión.

Ahora crearemos una dependencia reutilizable que permita restringir endpoints según los roles del usuario.

Por ejemplo:

``` python

Depends(require_roles("admin"))
```

De esta manera, un usuario con rol user no podrá acceder a operaciones reservadas a administradores.

## 2. Crear la dependencia de autorización

Abre: src/idp_service/app/dependencies/auth.py

**¿Qué hacen los cambios?**

Primero, get_current_user verifica el JWT y recupera al usuario activo.

Después consultamos PostgreSQL para conocer sus roles.

Finalmente comprobamos si tiene alguno de los roles permitidos.

Importante: los roles se consultan en PostgreSQL, no se aceptan directamente desde el JWT.

Esto nos permitirá modificar los roles de un usuario sin tener que esperar a que expire su token.

## 3. Crear un endpoint de prueba

Vamos a crear un endpoint protegido para administradores.

Crea: src/idp_service/app/routers/admin.py

## 4. Registrar el router

Abre: src/idp_service/app/main.py

Y registra el router admin

## 5. Probarlo desde Swagger

Arranca el servicio: uv run fastapi dev
Entra en el endpoint de docs del servicio. http://127.0.0.1:8000/docs.

Deberías encontrar:

Administration → GET /api/v1/admin/check

Vamos a realizar dos pruebas.

**Prueba A**: sin JWT

Ejecuta /api/v1/admin/check sin autenticarte.

Esperamos:

HTTP 401 Unauthorized

``` json

{
  "detail": "No se ha podido autenticar la petición."
}
```

**Prueba B**: usuario con rol user

Utiliza el JWT del usuario que registramos anteriormente.

Ejecuta: GET /api/v1/admin/check

``` json

{
  "detail": "No tienes permisos para esta operación."
}

```

¡Y este resultado sería correcto!

Significa que el usuario está autenticado, pero no tiene permisos administrativos.

## 6. ¿Y cómo probaremos el rol admin?

Aquí quiero mantener una decisión que tomamos anteriormente:

Dejamos UserAdminCreate para más adelante.

Por tanto, no vamos a implementar todavía la creación administrativa de usuarios.

Para comprobar el acceso de un administrador, posteriormente podremos preparar un procedimiento controlado que asigne el rol admin a un usuario de pruebas existente.

No recomiendo modificar manualmente las relaciones de roles sin preparar antes una operación reproducible.

