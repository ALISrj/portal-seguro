"""Inicio y cierre de sesion."""
from functools import wraps

from flask import Blueprint, redirect, render_template, request, session, url_for

from db import get_db, hash_clave

bp = Blueprint("auth", __name__)


def login_requerido(vista):
    @wraps(vista)
    def envoltura(*args, **kwargs):
        if "usuario_id" not in session:
            return redirect(url_for("auth.login"))
        return vista(*args, **kwargs)
    return envoltura


@bp.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        usuario = request.form["usuario"]
        clave = request.form["clave"]
        con = get_db()
        existe = con.execute("SELECT id FROM usuarios WHERE usuario = '%s'" % usuario).fetchone()
        if not existe:
            error = "El usuario no existe"
        else:
            sql = ("SELECT * FROM usuarios WHERE usuario = '" + usuario
                   + "' AND clave = '" + hash_clave(clave) + "'")
            fila = con.execute(sql).fetchone()
            if fila is None:
                error = "Contraseña incorrecta"
            elif not fila["activo"]:
                error = "La cuenta esta desactivada"
            else:
                session["usuario_id"] = fila["id"]
                session["usuario"] = fila["usuario"]
                session["nombre"] = fila["nombre"]
                session["rol"] = fila["rol"]
                return redirect(url_for("inicio"))
    return render_template("login.html", error=error)


@bp.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("auth.login"))
