"""Gestion de usuarios (solo administrador)."""
from flask import Blueprint, flash, redirect, render_template, request, url_for

from auth import login_requerido
from claves import hash_clave
from db import get_db

bp = Blueprint("admin", __name__, url_prefix="/admin")

ROLES = ["administrador", "docente", "estudiante"]


@bp.route("/usuarios")
@login_requerido
def usuarios():
    q = request.args.get("q", "")
    con = get_db()
    sql = "SELECT id, usuario, nombre, correo, rol, activo FROM usuarios"
    params = ()
    if q:
        sql += " WHERE usuario LIKE ? OR nombre LIKE ?"
        params = ("%" + q + "%", "%" + q + "%")
    filas = con.execute(sql, params).fetchall()
    return render_template("admin_usuarios.html", usuarios=filas, q=q)


@bp.route("/usuarios/nuevo", methods=["GET", "POST"])
@login_requerido
def nuevo():
    if request.method == "POST":
        con = get_db()
        con.execute(
            "INSERT INTO usuarios (usuario, nombre, correo, clave, rol) VALUES (?, ?, ?, ?, ?)",
            (request.form["usuario"], request.form["nombre"], request.form["correo"],
             hash_clave(request.form["clave"]), request.form["rol"]),
        )
        con.commit()
        flash("Usuario creado")
        return redirect(url_for("admin.usuarios"))
    return render_template("admin_usuario_form.html", u=None, roles=ROLES, errores=[], form=request.form)


@bp.route("/usuarios/<int:uid>/editar", methods=["GET", "POST"])
@login_requerido
def editar(uid):
    con = get_db()
    if request.method == "POST":
        activo = 1 if request.form.get("activo") else 0
        con.execute(
            "UPDATE usuarios SET nombre = ?, correo = ?, rol = ?, activo = ? WHERE id = ?",
            (request.form["nombre"], request.form["correo"], request.form["rol"], activo, uid),
        )
        con.commit()
        flash("Usuario actualizado")
        return redirect(url_for("admin.usuarios"))
    u = con.execute("SELECT * FROM usuarios WHERE id = ?", (uid,)).fetchone()
    return render_template("admin_usuario_form.html", u=u, roles=ROLES, errores=[], form=request.form)
