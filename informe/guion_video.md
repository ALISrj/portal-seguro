# Guion del video demostrativo (6 min 15 s)

Preparación: borrar `portal.db`, ejecutar `.venv/bin/python app.py` y abrir http://127.0.0.1:5050.
Tener a mano una terminal con el proyecto y las contraseñas de `semilla.ejemplo.json`.
Sugerencia: Alex presenta los bloques 1 a 4 y Sebastián los bloques 5 a 8.

| Tiempo | Bloque | Qué se muestra | Qué se dice |
|---|---|---|---|
| 0:00 – 0:28 | 1. Presentación | Portada del informe y pantalla de inicio de sesión | Integrantes, objetivo del proyecto, tecnologías (Flask y SQLite) y los tres roles. |
| 0:28 – 1:12 | 2. Arquitectura | Diagrama de componentes; abrir `seguridad.py` en la tabla `PERMISOS` y `control_de_acceso` | Toda petición pasa por un punto único: autenticación, autorización y CSRF. Lo que no está en la tabla se deniega. |
| 1:12 – 2:12 | 3. Funcionamiento por rol | Entrar como `admin`: crear un usuario, editar un rol. Salir. Entrar como `docente1`: modificar una nota. Salir. Entrar como `estudiante1`: ver solo sus notas | El menú cambia según el rol. Separación de funciones entre administrador y docente. |
| 2:12 – 2:56 | 4. Control de acceso (CP3) | Con `estudiante1`, escribir `/admin/usuarios`, `/notas` y `/perfil/1` en la barra de direcciones | El menú oculto no es el control: el servidor responde 403 y 404. |
| 2:56 – 3:44 | 5. Entradas maliciosas (CP2 y CP4) | Cerrar sesión. Probar usuario `admin'--`. Luego 5 contraseñas incorrectas con `estudiante2` y la correcta al sexto intento | Consultas parametrizadas, mensaje único y bloqueo temporal. |
| 3:44 – 4:16 | 6. Sesiones (CP5) | Entrar, abrir las herramientas del navegador (Application → Cookies) y mostrar `HttpOnly` y `SameSite`. Cerrar sesión y pulsar Atrás o pedir `/portal` | La sesión se elimina en el servidor, no solo la cookie. |
| 4:16 – 5:15 | 7. Validación y auditoría | Entrar como `admin`, intentar crear un usuario con datos inválidos (CP4) y abrir Auditoría: se ven todos los intentos anteriores. Desbloquear `estudiante2` guardando su ficha | Todo intento queda registrado, sin contraseñas. |
| 5:15 – 5:55 | 8. Revisión de código | Terminal: `git log --oneline`, `git diff v1 v2 -- auth.py`, `.venv/bin/pytest` (23 pasan). Opcional: `git checkout v1`, `pytest` (18 fallan), `git checkout main` | Ciclos de revisión-corrección: qué encontraron las herramientas, qué encontró la revisión manual y cómo se corrigió. |
| 5:55 – 6:15 | 9. Cierre | Tabla de hallazgos del informe | Una conclusión por integrante. |

Notas:
- El enunciado exige al menos una prueba de seguridad en el video; los bloques 4, 5 y 6 cubren cuatro de los cinco casos.
- Si se muestra la versión 1 en vivo, hacerlo en un segundo puerto para no mezclar bases de datos:
  `git worktree add ../portal-v1 v1` y, desde esa carpeta, `../portal-seguro/.venv/bin/flask --app app run -p 5051`.

La narración palabra por palabra, con el conteo por bloque, está en `guion_narracion.md`.
