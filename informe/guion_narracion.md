# Narración del video, palabra por palabra

Ritmo previsto: unas 105 palabras por minuto de bloque. Es más lento que el habla normal (140 a 150)
porque en cada bloque hay pausas para escribir, hacer clic y dejar ver la pantalla.
Reparto sugerido: Alex, bloques 1 a 4; Sebastián, bloques 5 a 9.

## Bloque 1. Presentación (0:00 a 0:35) · Alex
EN PANTALLA: portada del informe; luego la pantalla de inicio de sesión.

Hola, somos Alex Ramírez y Sebastián Calderón, del grupo cuatro del paralelo A. Este es nuestro proyecto de Seguridad de la Información: un portal académico con gestión de usuarios y control de acceso basado en roles. Lo desarrollamos en Python con Flask y una base de datos SQLite. Tiene tres roles: administrador, docente y estudiante.

## Bloque 2. Arquitectura (0:35 a 1:30) · Alex
EN PANTALLA: diagrama de componentes; luego `seguridad.py`, tabla `PERMISOS` y función `control_de_acceso`.

La idea central de la arquitectura es que toda petición pasa por un único punto de control antes de llegar a cualquier pantalla. Ese punto hace tres comprobaciones en orden. Primero, autenticación: que exista una sesión válida guardada en el servidor. Segundo, autorización: que el rol del usuario esté en esta tabla de permisos. Y tercero, que los formularios traigan un token contra falsificación de peticiones. Lo importante es la denegación por defecto: si una ruta no aparece en la tabla, nadie puede entrar. Así no dependemos de acordarnos de proteger cada pantalla.

## Bloque 3. Funcionamiento por rol (1:30 a 2:45) · Alex
EN PANTALLA: entrar como `admin`, crear un usuario, abrir su edición, salir; entrar como `docente1`, cambiar una nota, salir; entrar como `estudiante1`, abrir el portal.

Entramos como administrador. El menú muestra Usuarios y Auditoría. Creamos un usuario nuevo: el sistema exige una contraseña de al menos diez caracteres con mayúsculas, minúsculas, números y un símbolo. También podemos cambiar el rol de una cuenta o desactivarla. Fíjense en que el administrador no tiene acceso a las notas. Ahora cerramos sesión y entramos como docente. El menú cambia: aparece el sistema administrativo, donde puede modificar las notas, pero no ve la gestión de usuarios. Eso es separación de funciones. Por último entramos como estudiante. Solo tiene el portal académico y su perfil, y en el portal ve únicamente sus propias notas, no las de sus compañeros.

## Bloque 4. Acceso no autorizado (2:45 a 3:40) · Alex
EN PANTALLA: con `estudiante1`, escribir `/admin/usuarios`, `/notas` y `/perfil/1` en la barra de direcciones.

Ocultar un enlace del menú no es seguridad. Seguimos como estudiante y escribimos directamente la dirección de la gestión de usuarios. El servidor responde cuatrocientos tres, acceso prohibido. Lo mismo con el sistema de notas. Y si intentamos abrir el perfil del usuario número uno, que es el administrador, la ruta ni siquiera existe: cada persona solo puede ver su propio perfil, porque el identificador sale de la sesión y no de la dirección. En nuestra primera versión estas tres pruebas funcionaban, y un estudiante podía cambiarle la contraseña al administrador.

## Bloque 5. Entradas maliciosas (3:40 a 4:40) · Sebastián
EN PANTALLA: cerrar sesión; usuario `admin'--`; después cinco contraseñas incorrectas con `estudiante2` y la correcta al sexto intento.

Ahora atacamos el inicio de sesión. Escribimos admin, comilla, dos guiones, que es una inyección SQL clásica. En la primera versión esto nos dejaba entrar como administrador sin contraseña. Ahora se rechaza, porque todas las consultas usan parámetros y el texto nunca se interpreta como código. El mensaje es siempre el mismo, así no revelamos si un usuario existe. Probamos también fuerza bruta: cinco contraseñas incorrectas seguidas con el segundo estudiante. Al sexto intento ponemos la contraseña correcta y tampoco entra, porque la cuenta quedó bloqueada quince minutos.

## Bloque 6. Sesiones (4:40 a 5:20) · Sebastián
EN PANTALLA: entrar; ficha con los atributos de la cookie de sesión; cerrar sesión; pedir `/portal`.

Iniciamos sesión y revisamos la cookie que guarda el navegador. Solo contiene dos tokens aleatorios, sin el usuario ni el rol, y está marcada como HttpOnly y SameSite, así que un script no puede leerla. Cerramos sesión y pedimos otra vez el portal: nos devuelve al inicio de sesión. La sesión se borra en el servidor, de modo que una copia de la cookie ya no sirve.

## Bloque 7. Auditoría (5:20 a 6:00) · Sebastián
EN PANTALLA: entrar como `admin`; abrir Auditoría; abrir la ficha de `estudiante2` y guardar.

Entramos como administrador y abrimos la bitácora. Aquí está todo lo que hicimos: el intento de inyección, los accesos denegados del estudiante, los cinco fallos y el bloqueo de la cuenta, con fecha, usuario y dirección. Nunca se guardan contraseñas. Desde aquí el administrador también puede desbloquear la cuenta.

## Bloque 8. Revisión de código (6:00 a 6:50) · Sebastián
EN PANTALLA: terminal con `git log --oneline`, `git diff v1 f7e6e95 -- auth.py` y `pytest -q`.

Para la revisión de código trabajamos en ciclos, y cada uno quedó en el historial de git. Revisamos la primera versión con Bandit, Semgrep, una revisión manual y veintitrés pruebas automáticas. Encontramos ocho debilidades. Las herramientas detectaron solo dos; las más graves, como la falta de autorización, salieron de la revisión manual. Aquí se ve una corrección: la consulta concatenada pasa a ser parametrizada. Hoy las veintitrés pruebas pasan y las herramientas no reportan hallazgos.

## Bloque 9. Cierre (6:50 a 7:15) · los dos
EN PANTALLA: tabla de hallazgos del informe.

Alex: Aprendimos que una aplicación puede funcionar bien y ser insegura al mismo tiempo.
Sebastián: Y que es mejor un solo control central que muchas comprobaciones repartidas. Gracias.

## Conteo

| Bloque | Duración | Palabras | Voz a ritmo normal (145 ppm) | Margen para acciones en pantalla |
|---|---|---|---|---|
| 1. Presentación | 35 s | 55 | 23 s | 12 s |
| 2. Arquitectura | 55 s | 93 | 38 s | 17 s |
| 3. Funcionamiento por rol | 75 s | 109 | 45 s | 30 s |
| 4. Acceso no autorizado | 55 s | 91 | 38 s | 17 s |
| 5. Entradas maliciosas | 60 s | 88 | 36 s | 24 s |
| 6. Sesiones | 40 s | 61 | 25 s | 15 s |
| 7. Auditoría | 40 s | 49 | 20 s | 20 s |
| 8. Revisión de código | 50 s | 75 | 31 s | 19 s |
| 9. Cierre | 25 s | 26 | 11 s | 14 s |
| **Total** | **7 min 15 s** | **647** | **4 min 28 s** | **2 min 47 s** |

El límite del enunciado es de 5 a 8 minutos. Si al ensayar se pasan de 8, recorten el bloque 3
(crear solo el usuario, sin cambiar el rol) y, en el bloque 5, dejen los cinco intentos fallidos
hechos antes de grabar y muestren solo el sexto.
