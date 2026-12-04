"""Controles de seguridad transversales.

Un unico punto (control_de_acceso) se ejecuta antes de CADA peticion y aplica, en orden:
  1. autenticacion  -> sesion valida en el servidor
  2. autorizacion   -> tabla PERMISOS (RBAC) con denegacion por defecto
  3. anti-CSRF      -> token en todos los POST
"""
import hashlib
import hmac
import re
import secrets
import time
from datetime import datetime

from flask import abort, g, redirect, request, session, url_for

from claves import errores_de_politica
from db import get_db

ROLES = ("administrador", "docente", "estudiante")
TODOS = frozenset(ROLES)

# ---- Politica RBAC: endpoint -> roles permitidos. Lo que no esta aqui, se deniega. ----
PUBLICOS = frozenset({"auth.login", "static"})
PERMISOS = {
    "inicio":                 TODOS,
    "auth.logout":            TODOS,
    "recursos.portal":        TODOS,
    "recursos.perfil":        TODOS,
    "recursos.cambiar_clave": TODOS,
    "recursos.notas":         {"docente"},
    "recursos.editar_nota":   {"docente"},
    "admin.usuarios":         {"administrador"},
    "admin.nuevo":            {"administrador"},
    "admin.editar":           {"administrador"},
    "admin.auditoria":        {"administrador"},
}

MAX_INTENTOS = 5
SEGUNDOS_BLOQUEO = 15 * 60
SEGUNDOS_INACTIVIDAD = 15 * 60
SEGUNDOS_SESION = 8 * 60 * 60

RE_USUARIO = re.compile(r"[a-z0-9_.]{3,30}")
RE_NOMBRE = re.compile(r"[A-Za-zÁÉÍÓÚÜÑáéíóúüñ' .-]{2,60}")
RE_CORREO = re.compile(r"[A-Za-z0-9._%+-]{1,64}@[A-Za-z0-9.-]{1,180}\.[A-Za-z]{2,10}")


# ---------------- Registro de eventos ----------------
def auditar(evento, resultado, detalle="", usuario=None):
    """Guarda un evento de seguridad. Nunca recibe contraseñas ni tokens."""
    if usuario is None and g.get("usuario") is not None:
        usuario = g.usuario["usuario"]
    usuario = re.sub(r"[^\x20-\x7e]", "?", str(usuario or "-"))[:40]
    con = get_db()
    con.execute(
        "INSERT INTO auditoria (fecha, usuario, ip, evento, resultado, detalle) VALUES (?, ?, ?, ?, ?, ?)",
        (datetime.now().isoformat(sep=" ", timespec="seconds"), usuario, request.remote_addr,
         evento, resultado, detalle[:200]),
    )
    con.commit()


# ---------------- Sesiones en el servidor ----------------
def _hash_token(token):
    return hashlib.sha256(token.encode()).hexdigest()


def crear_sesion(usuario_id):
    session.clear()                                   # evita fijacion de sesion
    token = secrets.token_urlsafe(32)
    ahora = time.time()
    con = get_db()
    con.execute("DELETE FROM sesiones WHERE creada < ?", (ahora - SEGUNDOS_SESION,))
    con.execute("INSERT INTO sesiones (token_hash, usuario_id, creada, ultima, ip) VALUES (?, ?, ?, ?, ?)",
                (_hash_token(token), usuario_id, ahora, ahora, request.remote_addr))
    con.commit()
    session["token"] = token
    session["csrf"] = secrets.token_urlsafe(32)


def cerrar_sesion():
    token = session.get("token")
    if token:
        con = get_db()
        con.execute("DELETE FROM sesiones WHERE token_hash = ?", (_hash_token(token),))
        con.commit()
    session.clear()


def cerrar_sesiones_de(usuario_id, excepto_actual=False):
    """Revoca las sesiones de un usuario (cambio de rol, desactivacion o cambio de clave)."""
    con = get_db()
    if excepto_actual:
        con.execute("DELETE FROM sesiones WHERE usuario_id = ? AND token_hash <> ?",
                    (usuario_id, _hash_token(session.get("token", ""))))
    else:
        con.execute("DELETE FROM sesiones WHERE usuario_id = ?", (usuario_id,))
    con.commit()


def cargar_usuario():
    """Resuelve g.usuario a partir del token de la cookie; el rol se lee siempre de la base."""
    g.usuario = None
    token = session.get("token")
    if not token:
        return
    con = get_db()
    ahora = time.time()
    fila = con.execute(
        "SELECT u.id, u.usuario, u.nombre, u.correo, u.rol, u.activo, s.creada, s.ultima, s.token_hash "
        "FROM sesiones s JOIN usuarios u ON u.id = s.usuario_id WHERE s.token_hash = ?",
        (_hash_token(token),),
    ).fetchone()
    vigente = (fila is not None and fila["activo"]
               and ahora - fila["ultima"] <= SEGUNDOS_INACTIVIDAD
               and ahora - fila["creada"] <= SEGUNDOS_SESION)
    if not vigente:
        cerrar_sesion()
        return
    con.execute("UPDATE sesiones SET ultima = ? WHERE token_hash = ?", (ahora, fila["token_hash"]))
    con.commit()
    g.usuario = fila


# ---------------- Anti-CSRF ----------------
def csrf_token():
    if "csrf" not in session:
        session["csrf"] = secrets.token_urlsafe(32)
    return session["csrf"]


# ---------------- Punto unico de control ----------------
def control_de_acceso():
    cargar_usuario()
    endpoint = request.endpoint
    if endpoint is None:                              # ruta inexistente -> 404
        return None
    if endpoint not in PUBLICOS:
        if g.usuario is None:
            return redirect(url_for("auth.login"))
        if g.usuario["rol"] not in PERMISOS.get(endpoint, ()):
            auditar("ACCESO_DENEGADO", "DENEGADO", f"{request.method} {request.path}")
            abort(403)
    if request.method == "POST":
        enviado = request.form.get("csrf_token", "")
        esperado = session.get("csrf", "")
        if not esperado or not hmac.compare_digest(enviado.encode(), esperado.encode()):
            auditar("CSRF_RECHAZADO", "DENEGADO", f"POST {request.path}")
            abort(400)
    return None


# ---------------- Validacion de entradas (lista blanca) ----------------
def validar_datos_usuario(form, nuevo):
    """Devuelve (datos_limpios, errores). Solo pasa lo que coincide con el formato esperado."""
    datos = {
        "nombre": form.get("nombre", "").strip(),
        "correo": form.get("correo", "").strip().lower(),
        "rol": form.get("rol", ""),
    }
    errores = []
    if nuevo:
        datos["usuario"] = form.get("usuario", "").strip().lower()
        datos["clave"] = form.get("clave", "")
        if not RE_USUARIO.fullmatch(datos["usuario"]):
            errores.append("El usuario debe tener de 3 a 30 caracteres: letras minúsculas, números, punto o guion bajo.")
        errores += errores_de_politica(datos["clave"])
    if not RE_NOMBRE.fullmatch(datos["nombre"]):
        errores.append("El nombre solo admite letras y espacios (2 a 60 caracteres).")
    if not RE_CORREO.fullmatch(datos["correo"]):
        errores.append("El correo no tiene un formato válido.")
    if datos["rol"] not in ROLES:
        errores.append("El rol seleccionado no existe.")
    return datos, errores


def validar_nota(texto):
    """Devuelve la nota como numero entre 0 y 10, o None si no es valida."""
    if not re.fullmatch(r"\d{1,2}([.,]\d{1,2})?", texto.strip()):
        return None
    valor = float(texto.strip().replace(",", "."))
    return valor if 0 <= valor <= 10 else None
