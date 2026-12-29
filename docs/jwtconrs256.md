# Generación de tokens JWT con RS256

## 1. ¿Qué es RS256 y por qué lo utilizaremos?

RS256 utiliza criptografía asimétrica: una clave privada firma los tokens y una clave pública permite verificar sus firmas. PyJWT admite ambas operaciones.

Esto encaja perfectamente con nuestra arquitectura de microservicios.

| Componente | Responsabilidad |
| ---------- | --------------- |
| IdP | Autentica usuarios y emite JWT |
| Clave privada | Firma los tokens |
| Clave pública | Permite verificar los tokens |
| Microservicios | Validan los JWT recibidos |
| Vault | Protege el material criptográfico |

La ventaja es que los microservicios no necesitan conocer la clave privada.

## 2. ¿Cómo integraremos HashiCorp Vault?

Tenemos dos posibilidades.

**Opción A**: Vault KV v2

Almacenamos una pareja de claves RSA en Vault:

private_key
public_key

El IdP recupera la clave privada para firmar.

Es una implementación relativamente sencilla, pero la clave privada sale de Vault y llega a la memoria de nuestra aplicación.

**Opción B**: Vault Transit

Vault conserva la clave privada y realiza las operaciones de firma. El IdP le solicita una firma, pero no necesita recuperar la clave privada.

Esta alternativa permite mantener el material privado dentro de Vault.

Nosotros vamos a implementar la Opción B Vault Transit

## 3. Arquitectura que construiremos

El proceso será:

1. El usuario envía sus credenciales a /api/v1/auth/login.
2. AuthService comprueba el usuario y su contraseña.
3. TokenService prepara el contenido del JWT.
4. Vault Transit firma el contenido mediante RS256.
5. El IdP devuelve el token al cliente.
6. Los demás microservicios verifican la firma mediante la clave pública.

No necesitamos modificar las tablas de PostgreSQL para esta primera implementación.

## 4. dependencias

PyJWT proporciona las herramientas necesarias para trabajar con JWT y firmas RSA.

Con Vault Transit, utilizaremos además hvac, que ya tenemos instalado. (pyjwt[crypto])

## 5. Definir el contenido de nuestros JWT

Propongo que los tokens incluyan inicialmente estas declaraciones (claims):

| Claim | Significado |
| ----- | ----------- |
| sub | UUID del usuario |
| iss | Identificador del IdP emisor |
| aud | Servicio destinatario |
| iat | Fecha de emisión |
| nbf | Fecha desde la que es válido |
| exp | Fecha de expiración |
| jti | Identificador único del token |

También añadiremos un identificador de clave kid en la cabecera del JWT, para facilitar la futura rotación de claves.

Al verificar los tokens, comprobaremos explícitamente la firma, el algoritmo permitido, el emisor, el destinatario y la expiración. PyJWT permite validar estas propiedades.

No incluiremos contraseñas, hashes ni secretos en el JWT.

## 6. Configuración propuesta

En nuestro .env añadiremos:

``` powershell

JWT_ALGORITHM=RS256
JWT_ISSUER=idp-service
JWT_AUDIENCE=api-services
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=15

VAULT_TRANSIT_MOUNT_POINT=transit
VAULT_TRANSIT_KEY_NAME=idp-jwt-signing
```

De momento son valores de configuración propuestos. Tendremos que crear la clave correspondiente en Vault antes de utilizarlos.

## 7. Nuevos componentes

Añadiremos:

* TokenService tendrá dos responsabilidades principales:

``` python
async def create_access_token(...):
    ...
```

``` python
async def verify_access_token(...):

```

La firma se delegará a Vault Transit.

Posteriormente publicaremos las claves públicas mediante un endpoint JWKS para que los demás microservicios puedan verificar los tokens.

## 8. Vault Transit

Antes de modificar AuthService o el endpoint de login, vamos a preparar la infraestructura criptográfica.

Nuestro primer paso será:

1. Comprobar si tienes habilitado el motor Transit en Vault.
2. Habilitarlo si todavía no existe.
3. Crear una clave RSA de firma llamada idp-jwt-signing.
4. Configurar los permisos necesarios para que el IdP pueda utilizarla.
5. Probar una operación de firma.

Después implementaremos TokenService y conectaremos la emisión de JWT con el login.

### 1. ¿Qué vamos a configurar?

Nuestra arquitectura será:

``` text

                  FastAPI IdP
                      |
                      |
                Vault Transit
                      |
             Clave RSA privada
                      |
                Firma digital
                      |
                      v
                   JWT RS256
                      |
                      v
                 Microservicios
                      |
              Clave RSA pública
                      |
              Verificar firma
```

Vault Transit permite realizar operaciones de firma y verificación criptográfica.

Utilizaremos estos nombres:

| Elemento | Valor |
| -------- | ----- |
| Motor de secretos | transit |
| Nombre de la clave | idp-jwt-signing |
| Tipo de clave	| rsa-2048 |
| Algoritmo JWT	| RS256 |
| Hash | SHA-256 |
| Esquema de firma | PKCS#1 v1.5 |

Importante: RS256 utiliza RSA con SHA-256 y PKCS#1 v1.5. No debemos confundirlo con RSA-PSS, que corresponde a PS256.

### 2. Habilitar el motor Transit

Tenemos varias maneras de hacerlo, pero utilizaremos la interfaz web de Vault para evitar complicaciones con los tokens de administración en PowerShell.

#### Paso 1

En el menú de Vault, entra en:

Secrets Engines

Verás los motores que tienes habilitados.

Entre ellos debería aparecer nuestro motor KV v2, que ya utilizamos para recuperar las credenciales de PostgreSQL.

#### Paso 2

Pulsa Enable new engine.

Selecciona Transit.

Introduce como ruta: transit

### 3. Crear nuestra clave RSA

Ahora necesitamos crear la clave que utilizará el IdP.

En la interfaz de Vault:

1. Entra en el motor transit.
2. Busca la opción para crear una clave.
3. Introduce los siguientes valores:

Nombre: idp-jwt-signing
Tipo: rsa-2048
Exportable: false
Allow plaintext backup: false

Si aparecen opciones de derivación de claves, déjalas desactivadas.

Pulsa el botón de creación.

Vault permite crear claves RSA de 2048, 3072 y 4096 bits.

**¿Por qué no permitimos exportar la clave?**

Porque queremos que la clave privada permanezca protegida por Vault.

Nuestro IdP no necesitará recuperarla.

Solamente solicitará a Vault que firme determinados datos.

### 4. Comprobar la clave creada

Dentro del motor Transit, selecciona: idp-jwt-signing

Deberías poder consultar información como:

``` text

Name: idp-jwt-signing
Type: rsa-2048
Latest version: 1
Exportable: false
```

### 5. Comprobar la firma desde Python

Para nuestra primera prueba vamos a utilizar hvac, que ya tenemos instalado en el proyecto.

Crearemos un pequeño script que:

1. Se conecte a Vault.
2. Recupere información de la clave.
3. Firme un mensaje de prueba.
4. Solicite a Vault que verifique la firma.

No generaremos todavía ningún JWT.

Antes de escribir el script, comprobaremos que el motor y la clave están disponibles.

### 6. Primera comprobación desde PowerShell

Ejecuta: uv run python -c "import hvac; print('hvac disponible')"

Esperamos: hvac disponible

1. Crear el script de prueba

creamos Crea este archivo: src/idp_service/app/scripts/test_transit_sign.py

**¿Qué hace este código?**

Utiliza directamente: vault.client.secrets.transit

No necesitamos crear otro cliente hvac.

La biblioteca permite utilizar el motor Transit para firmar y verificar datos mediante sus métodos sign_data() y verify_signed_data().

Un detalle importante: el parámetro hash_input contiene el mensaje codificado en Base64. Con prehashed=False, Vault calcula el hash SHA-256 antes de firmarlo.

Utilizamos pkcs1v15 porque estamos preparando la firma que necesitaremos para JWT RS256.

2. Ejecutar la prueba

Ejecuta: uv run python -m idp_service.app.scripts.test_transit_sign

Nos muestra:

``` text
PS C:\desarrollo\python\servicios\idp-service> uv run python -m idp_service.app.scripts.test_transit_sign
=== Prueba de Vault Transit RSA ===
Autenticación con Vault: OK
Clave: idp-jwt-signing
Tipo: rsa-2048
Versión: 1

Firma generada correctamente
Identificador: v1
Firma válida: True
Firma con mensaje modificado: False

Todas las comprobaciones superadas
```

3. Si aparece un error de permisos

Es posible que el token que utiliza actualmente tu aplicación tenga permisos para leer secretos KV, pero no para utilizar Transit.

En ese caso, necesitaremos configurar una política de Vault que permita acceder exclusivamente a las operaciones necesarias.

Para el IdP, las rutas relevantes serán:

``` text
1. transit/keys/idp-jwt-signing
2. transit/sign/idp-jwt-signing
3. transit/verify/idp-jwt-signing
```

No necesitaremos conceder permisos administrativos sobre todo el motor Transit.

## 9. Implementar TokenService

Crea el archivo: src/idp_service/app/services/token_service.py

**¿Qué hace este servicio?**

Generación:

1. Construye la cabecera JWT.
2. Construye las declaraciones del usuario.
3. Codifica ambos elementos utilizando Base64URL.
4. Envía los datos a Vault Transit.
5. Recibe la firma RSA.
6. Construye el JWT completo.

Vault Transit admite operaciones de firma con RSA y permite especificar el algoritmo hash y el esquema de firma.

Verificación:

1. Lee el identificador kid.
2. Recupera la clave pública correspondiente.
3. Comprueba la firma RS256.
4. Valida iss, aud, exp, nbf y los demás campos obligatorios.

PyJWT permite exigir la presencia de determinadas declaraciones y comprobar el emisor, destinatario y fechas de validez.

**Detalle importante**: el kid permite identificar la versión de la clave utilizada para firmar. Esto nos ayudará cuando implementemos la rotación de claves.

#### Crear una prueba real

Crea: src/idp_service/app/scripts/test_token_service.py

Esta prueba utiliza un UUID ficticio. No crea usuarios ni modifica PostgreSQL.

#### Ejecutar la prueba

Desde powershell ejecuta: uv run python -m idp_service.app.scripts.test_token_service


``` text

PS C:\desarrollo\python\servicios\idp-service> uv run python -c "from idp_service.app.core.config import settings; print(settings.vault_transit_mount_point); print(settings.vault_transit_key_name)"
transit
idp-jwt-signing
PS C:\desarrollo\python\servicios\idp-service> uv run python -m idp_service.app.scripts.test_token_service
=== Prueba de TokenService RS256 ===
Usuario de prueba: 4a449ccc-3309-4b34-807e-5a4334a382d5

JWT generado correctamente
Longitud del token: 660

Verificación correcta
Subject: 4a449ccc-3309-4b34-807e-5a4334a382d5
Issuer: idp-service
Audience: api-services

Token modificado rechazado correctamente

Todas las comprobaciones superadas
```

## 10. Integrar TokenService con AuthService.

Ahora vamos a conectar AuthService con TokenService, de manera que, cuando un usuario se autentique correctamente, nuestro IdP genere un JWT firmado mediante Vault Transit.

Mantendremos la separación de responsabilidades que hemos venido utilizando.

### 1. Cómo quedará la autenticación

El proceso será:

1. El usuario envía su nombre y contraseña a /api/v1/auth/login.
2. AuthService comprueba las credenciales contra PostgreSQL.
3. Si son correctas, solicita a TokenService un JWT.
4. TokenService utiliza Vault Transit para firmarlo con RS256.
5. FastAPI devuelve el token al cliente.

El formato de respuesta incluirá access_token y token_type, siguiendo el patrón de tokens Bearer utilizado por FastAPI.

### 2. Crear el esquema de respuesta JWT

Vamos a mantener separados los esquemas de autenticación y los de tokens.

Crea: src/idp_service/app/schemas/token.py

**¿Qué representa cada campo?**

* access_token: JWT firmado por Vault.
* token_type: indica que utilizaremos autenticación Bearer.
* expires_in: duración del token en segundos.

Por ejemplo, con una duración de 15 minutos:

``` json

{
  "access_token": "eyJhbGciOiJSUzI1NiIs...",
  "token_type": "bearer",
  "expires_in": 900
}
```

El token mostrado está abreviado y es únicamente ilustrativo.

### 3. Integrar TokenService en AuthService

Aquí quiero mantener una decisión arquitectónica importante:

AuthService seguirá siendo responsable de autenticar usuarios, pero también coordinará la emisión del token.

TokenService continuará siendo el único responsable de las operaciones JWT.

Abre: src/idp_service/app/services/auth_service.py

**¿Por qué hemos creado login()?**

Porque queremos mantener dos operaciones diferenciadas:

**authenticate()**

Comprueba las credenciales y devuelve un UserRead.

**login()**

Utiliza authenticate() y, si las credenciales son correctas, solicita la emisión de un JWT.

Esto nos permitirá reutilizar la autenticación en otras funcionalidades sin generar necesariamente un token.

### 4. Modificar el endpoint de login

Ahora vamos a conectar el router con el nuevo método.

Abre: src/idp_service/app/routers/auth.py

**Una observación importante**

Hemos documentado el error HTTP 503, pero todavía no hemos implementado su gestión específica.

Si Vault no está disponible, el error podría propagarse como HTTP 500.

Más adelante añadiremos una excepción propia, por ejemplo TokenSigningError, para controlar estos fallos sin revelar detalles internos del servicio.

### 5. Comprobar la documentación OpenAPI

Ejecuta:

``` powershell
uv run python -c "from idp_service.app.main import app; print(app.openapi()['paths']['/api/v1/auth/login']['post']['responses'])"
```

### 7. Arrancar nuestro IdP

Ejecutamos: uv run fastapi dev

Abre: http://127.0.0.1:8000/docs

Busca: Authentication → POST /api/v1/auth/login

Pulsa Try it out.

Introduce las credenciales de un usuario registrado.

``` json

```

En la pantalla tenemos un login exitoso
![Texto alternativo](imagenes/hNh0wwS5Ql.png)

En la pantalla tenemos un login fallido
![Texto alternativo](imagenes/wFlk0qCfXS.png)

### 8. ¿Qué hemos conseguido?

Con esta integración, nuestro IdP tendrá:

| Componente | Responsabilidad |
| ---------- | --------------- | 
| UserRepository | Consultar usuarios en PostgreSQL |
| AuthService.authenticate() | Verificar credenciales |
| AuthService.login() | Coordinar autenticación y emisión |
| TokenService | Crear y verificar JWT |
| Vault Transit | Firmar mediante RSA |
| /api/v1/auth/login | Entregar el access token |

La clave privada nunca sale de Vault.

Además, seguimos sin almacenar contraseñas en texto claro.

