"""Inicio y cierre de sesion."""
import time

from flask import Blueprint, redirect, render_template, request, url_for

from claves import LONGITUD_MAXIMA, hash_clave, verificar_clave
from db import get_db
from seguridad import MAX_INTENTOS, RE_USUARIO, SEGUNDOS_BLOQUEO, auditar, cerrar_sesion, crear_sesion

bp = Blueprint("auth", __name__)

# Mismo mensaje para usuario inexistente, clave incorrecta, cuenta bloqueada o desactivada
MENSAJE_GENERICO = "Usuario o contraseña incorrectos."
HASH_SENUELO = hash_clave(str(time.time()))


def autenticar(usuario, clave):
    con = get_db()
    fila = None
    if RE_USUARIO.fullmatch(usuario) and len(clave) <= LONGITUD_MAXIMA:
        fila = con.execute("SELECT * FROM usuarios WHERE usuario = ?", (usuario,)).fetchone()
    if fila is None:
        verificar_clave(HASH_SENUELO, clave[:LONGITUD_MAXIMA])    # tiempo de respuesta uniforme
        auditar("LOGIN_FALLIDO", "DENEGADO", "usuario inexistente o con formato invalido", usuario)
        return False
    if fila["bloqueado_hasta"] > time.time():
        auditar("LOGIN_FALLIDO", "DENEGADO", "cuenta bloqueada temporalmente", usuario)
        return False
    if not verificar_clave(fila["clave"], clave):
        intentos = fila["intentos_fallidos"] + 1
        if intentos >= MAX_INTENTOS:
            con.execute("UPDATE usuarios SET intentos_fallidos = 0, bloqueado_hasta = ? WHERE id = ?",
                        (time.time() + SEGUNDOS_BLOQUEO, fila["id"]))
            con.commit()
            auditar("LOGIN_FALLIDO", "DENEGADO", f"clave incorrecta (intento {intentos} de {MAX_INTENTOS})", usuario)
            auditar("CUENTA_BLOQUEADA", "ALERTA", f"{MAX_INTENTOS} intentos fallidos; bloqueo de 15 minutos", usuario)
        else:
            con.execute("UPDATE usuarios SET intentos_fallidos = ? WHERE id = ?", (intentos, fila["id"]))
            con.commit()
            auditar("LOGIN_FALLIDO", "DENEGADO", f"clave incorrecta (intento {intentos} de {MAX_INTENTOS})", usuario)
        return False
    if not fila["activo"]:
        auditar("LOGIN_FALLIDO", "DENEGADO", "cuenta desactivada", usuario)
        return False
    con.execute("UPDATE usuarios SET intentos_fallidos = 0, bloqueado_hasta = 0 WHERE id = ?", (fila["id"],))
    con.commit()
    crear_sesion(fila["id"])
    auditar("LOGIN_OK", "PERMITIDO", f"rol {fila['rol']}", usuario)
    return True


@bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        usuario = request.form.get("usuario", "").strip().lower()
        clave = request.form.get("clave", "")
        if autenticar(usuario, clave):
            return redirect(url_for("inicio"))
        return render_template("login.html", error=MENSAJE_GENERICO), 401
    return render_template("login.html", error=None)


@bp.route("/logout", methods=["POST"])
def logout():
    auditar("LOGOUT", "PERMITIDO")
    cerrar_sesion()                                   # borra la sesion en el servidor, no solo la cookie
    return redirect(url_for("auth.login"))
