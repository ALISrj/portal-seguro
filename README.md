# Portal Académico

Aplicación web de gestión de usuarios y control de acceso basado en roles (RBAC).
Proyecto de Aprendizaje Autónomo, Seguridad de la Información, UTPL.
Integrantes: Alex Israel Ramírez Jiménez y Sebastián Alejandro Calderón Bonilla.

Python 3.12 · Flask 3.1 · SQLite · Jinja2

## Ejecutar

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python app.py
```

Abrir http://127.0.0.1:5050. La base `portal.db` se crea sola en el primer arranque.
Para empezar de cero basta con borrar `portal.db`.

## Cuentas de prueba

Se cargan desde `semilla.ejemplo.json` (usuario, rol y contraseña de cada cuenta están en ese archivo).
Para usar otras, copiar el archivo como `semilla.json` (ignorado por git) y editarlo antes del primer arranque.

| Usuario | Rol | Acceso |
|---|---|---|
| `admin` | administrador | Usuarios, auditoría, portal, perfil |
| `docente1` | docente | Sistema administrativo (notas), portal, perfil |
| `estudiante1`, `estudiante2` | estudiante | Portal (solo sus notas), perfil |

## Estructura

| Archivo | Contenido |
|---|---|
| `app.py` | Fábrica de la aplicación, configuración segura, cabeceras y manejo de errores |
| `seguridad.py` | Punto único de control: sesiones en servidor, tabla RBAC, anti-CSRF, validación y auditoría |
| `claves.py` | Hash scrypt con sal y política de contraseñas |
| `auth.py` | Inicio y cierre de sesión, bloqueo por intentos fallidos |
| `admin.py` | Gestión de usuarios y bitácora |
| `recursos.py` | Portal, notas y perfil |
| `db.py`, `schema.sql` | Conexión, esquema y datos iniciales |
| `tests/` | 23 pruebas de seguridad (CP1 a CP7) |
| `evidencias/` | Salidas de pytest, Bandit y Semgrep de cada revisión, y capturas |
| `informe/` | Informe técnico (HTML y PDF) y guion del video |

## Pruebas y análisis estático

```bash
.venv/bin/pytest
.venv/bin/bandit app.py auth.py admin.py recursos.py db.py seguridad.py claves.py
.venv/bin/semgrep scan --metrics=off --config p/flask --config p/python --config p/owasp-top-ten --include='*.py' --exclude tests --exclude .venv .
```

## Ciclos de revisión-corrección

El historial de git conserva cada etapa. La versión 1 (etiqueta `v1`) es la primera versión funcional,
con las debilidades que se documentan en el informe; la etiqueta `v2` contiene las correcciones.

```bash
git log --oneline
git diff v1 v2 -- auth.py        # ver una corrección concreta
git checkout v1                  # volver a la versión vulnerable para demostrarla
.venv/bin/pytest                 # en v1: 18 fallan, 5 pasan
git checkout main
```

Para regenerar las capturas (requiere `pip install playwright` y Google Chrome), con la aplicación en marcha:

```bash
.venv/bin/python evidencias/capturar.py v2 http://127.0.0.1:5050
```

## Configuración para un despliegue real

- `PORTAL_SECRET_KEY`: clave de firma de la cookie. Si no se define, se genera una en `.clave_secreta`.
- `PORTAL_HTTPS=1`: marca la cookie como `Secure`. Usar siempre detrás de HTTPS.
- Ejecutar con un servidor WSGI (gunicorn o waitress), no con el servidor de desarrollo.
