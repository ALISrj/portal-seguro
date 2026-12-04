# Narración del video, palabra por palabra

Ritmo medido: Alex leyó el bloque 1 original (55 palabras) en 18 segundos, unas 183 palabras por minuto.
Con ese ritmo la voz ocupa cerca del 75 % de cada bloque; el resto es margen para respirar y dejar ver la pantalla.
Reparto sugerido: Alex, bloques 1 a 4; Sebastián, bloques 5 a 9.

## Bloque 1. Presentación (0:00 a 0:28) · Alex
EN PANTALLA: portada del informe; luego la pantalla de inicio de sesión.

Hola, somos Alex Ramírez y Sebastián Calderón, del grupo cuatro del paralelo A. Este es nuestro proyecto de Seguridad de la Información: un portal académico con gestión de usuarios y control de acceso basado en roles. Lo desarrollamos en Python con Flask y una base de datos SQLite. Tiene tres roles: administrador, docente y estudiante. En este video mostramos cómo funciona y cómo lo revisamos.

## Bloque 2. Arquitectura (0:28 a 1:12) · Alex
EN PANTALLA: diagrama de componentes; luego `seguridad.py`, tabla `PERMISOS` y función `control_de_acceso`.

La idea central de la arquitectura es que toda petición pasa por un único punto de control antes de llegar a cualquier pantalla. Ese punto hace tres comprobaciones en orden. Primero, autenticación: que exista una sesión válida guardada en el servidor. Segundo, autorización: que el rol del usuario esté en esta tabla de permisos. Y tercero, que los formularios traigan un token contra falsificación de peticiones. Lo importante es la denegación por defecto: si una ruta no aparece en la tabla, nadie puede entrar. Así no dependemos de acordarnos de proteger cada pantalla. Todo ese código está en un solo archivo.

## Bloque 3. Funcionamiento por rol (1:12 a 2:12) · Alex
EN PANTALLA: entrar como `admin`, crear un usuario, abrir su edición, salir; entrar como `docente1`, cambiar una nota, salir; entrar como `estudiante1`, abrir el portal.

Cada rol entra con su propia cuenta, y el menú se arma según los permisos de ese rol. Entramos como administrador. El menú muestra Usuarios y Auditoría. Creamos un usuario nuevo: el sistema exige una contraseña de al menos diez caracteres con mayúsculas, minúsculas, números y un símbolo. También podemos cambiar el rol de una cuenta o desactivarla. Fíjense en que el administrador no tiene acceso a las notas. Ahora cerramos sesión y entramos como docente. El menú cambia: aparece el sistema administrativo, donde puede modificar las notas, pero no ve la gestión de usuarios. Eso es separación de funciones. Por último entramos como estudiante. Solo tiene el portal académico y su perfil, y en el portal ve únicamente sus propias notas, no las de sus compañeros. Tres cuentas, tres vistas distintas del mismo sistema.

## Bloque 4. Acceso no autorizado (2:12 a 2:56) · Alex
EN PANTALLA: con `estudiante1`, escribir `/admin/usuarios`, `/notas` y `/perfil/1` en la barra de direcciones.

Ocultar un enlace del menú no es seguridad. Seguimos como estudiante y escribimos directamente la dirección de la gestión de usuarios. El servidor responde cuatrocientos tres, acceso prohibido. Lo mismo con el sistema de notas. Y si intentamos abrir el perfil del usuario número uno, que es el administrador, la ruta ni siquiera existe: cada persona solo puede ver su propio perfil, porque el identificador sale de la sesión y no de la dirección. En nuestra primera versión estas tres pruebas funcionaban, y un estudiante podía cambiarle la contraseña al administrador. Además, cada intento queda anotado en la bitácora, como veremos después.

## Bloque 5. Entradas maliciosas (2:56 a 3:44) · Sebastián
EN PANTALLA: cerrar sesión; usuario `admin'--`; después cinco contraseñas incorrectas con `estudiante2` y la correcta al sexto intento.

Ahora atacamos el inicio de sesión. Escribimos admin, comilla, dos guiones, que es una inyección SQL clásica. En la primera versión esto nos dejaba entrar como administrador sin contraseña. Ahora se rechaza, porque todas las consultas usan parámetros y el texto nunca se interpreta como código. El mensaje es siempre el mismo, así no revelamos si un usuario existe. Probamos también fuerza bruta: cinco contraseñas incorrectas seguidas con el segundo estudiante. Al sexto intento ponemos la contraseña correcta y tampoco entra, porque la cuenta quedó bloqueada quince minutos. En pantalla no se nota la diferencia, y eso es intencional: un atacante no sabe si falló la contraseña o si la cuenta está bloqueada.

## Bloque 6. Sesiones (3:44 a 4:16) · Sebastián
EN PANTALLA: entrar; ficha con los atributos de la cookie de sesión; cerrar sesión; pedir `/portal`.

Iniciamos sesión y revisamos la cookie que guarda el navegador. Solo contiene dos tokens aleatorios, sin el usuario ni el rol, y está marcada como HttpOnly y SameSite, así que un script no puede leerla. Cerramos sesión y pedimos otra vez el portal: nos devuelve al inicio de sesión. La sesión se borra en el servidor, de modo que una copia de la cookie ya no sirve. Además, la sesión caduca sola tras quince minutos sin actividad.

## Bloque 7. Validación y auditoría (4:16 a 5:15) · Sebastián
EN PANTALLA: entrar como `admin`; Usuarios, Nuevo usuario con datos inválidos y Guardar; abrir Auditoría; abrir la ficha de `estudiante2` y guardar.

Volvemos a entrar como administrador para probar la validación de entradas. En el formulario de usuario nuevo escribimos una etiqueta de script, un nombre con una sentencia para borrar la tabla, un correo mal formado y una contraseña de tres caracteres. El servidor rechaza todo y explica cada error. Nada se guarda, y el texto peligroso se muestra como simple texto, sin ejecutarse. Ahora abrimos la bitácora. Aquí está todo lo que hicimos: el intento de inyección, los accesos denegados del estudiante, los cinco fallos y el bloqueo de la cuenta, con fecha, usuario y dirección. Nunca se guardan contraseñas. Con esto podemos reconstruir quién intentó qué y cuándo. Guardamos la ficha del estudiante y su estado vuelve de bloqueado a activo.

## Bloque 8. Revisión de código (5:15 a 5:55) · Sebastián
EN PANTALLA: terminal con `git log --oneline`, `git diff v1 f7e6e95 -- auth.py` y `pytest -q`.

Para la revisión de código trabajamos en ciclos, y cada uno quedó en el historial de git. Revisamos la primera versión con Bandit, Semgrep, una revisión manual y veintitrés pruebas automáticas. Encontramos ocho debilidades. Las herramientas detectaron solo dos; las más graves, como la falta de autorización, salieron de la revisión manual. Aquí se ve una corrección: la consulta concatenada pasa a ser parametrizada. En rojo está la línea vulnerable y en verde la corregida. Hoy las veintitrés pruebas pasan y las herramientas no reportan hallazgos. Todo el proceso se puede repetir con estos mismos comandos.

## Bloque 9. Cierre (5:55 a 6:15) · los dos
EN PANTALLA: tabla de hallazgos del informe.

Alex: Aprendimos que una aplicación puede funcionar bien y ser insegura al mismo tiempo. Las pruebas que intentan romper el sistema fueron las que más nos enseñaron.
Sebastián: Y que es mejor un solo control central que muchas comprobaciones repartidas. Las herramientas ayudan, pero no reemplazan revisar el código con criterio. Gracias.

## Conteo

| Bloque | Duración | Palabras | Voz a 183 ppm | Margen |
|---|---|---|---|---|
| 1. Presentación | 28 s | 65 | 21 s | 7 s |
| 2. Arquitectura | 44 s | 101 | 33 s | 11 s |
| 3. Funcionamiento por rol | 60 s | 135 | 44 s | 16 s |
| 4. Acceso no autorizado | 44 s | 102 | 33 s | 11 s |
| 5. Entradas maliciosas | 48 s | 113 | 37 s | 11 s |
| 6. Sesiones | 32 s | 77 | 25 s | 7 s |
| 7. Validación y auditoría | 59 s | 122 | 40 s | 19 s |
| 8. Revisión de código | 40 s | 96 | 31 s | 9 s |
| 9. Cierre | 20 s | 50 | 16 s | 4 s |
| **Total** | **6:15** | **861** | **4:42** | **1:33** |

El enunciado pide de 5 a 8 minutos.
