"""Recursos protegidos: portal academico, notas y perfil."""
from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from auth import login_requerido
from claves import hash_clave
from db import get_db

bp = Blueprint("recursos", __name__)


@bp.route("/portal")
@login_requerido
def portal():
    notas = []
    if session["rol"] == "estudiante":
        notas = get_db().execute(
            "SELECT materia, nota FROM notas WHERE estudiante_id = ?", (session["usuario_id"],)
        ).fetchall()
    return render_template("portal.html", notas=notas)


@bp.route("/notas")
@login_requerido
def notas():
    if session["rol"] != "docente":
        return "No autorizado", 403
    filas = get_db().execute(
        "SELECT n.id, u.nombre, n.materia, n.nota FROM notas n JOIN usuarios u ON u.id = n.estudiante_id"
    ).fetchall()
    return render_template("notas.html", notas=filas)


@bp.route("/notas/<int:nid>", methods=["POST"])
@login_requerido
def editar_nota(nid):
    con = get_db()
    con.execute("UPDATE notas SET nota = ? WHERE id = ?", (request.form["nota"], nid))
    con.commit()
    flash("Nota actualizada")
    return redirect(url_for("recursos.notas"))


@bp.route("/perfil")
@login_requerido
def perfil():
    return redirect(url_for("recursos.perfil_de", uid=session["usuario_id"]))


@bp.route("/perfil/<int:uid>")
@login_requerido
def perfil_de(uid):
    u = get_db().execute("SELECT * FROM usuarios WHERE id = ?", (uid,)).fetchone()
    return render_template("perfil.html", u=u, errores=[])


@bp.route("/perfil/<int:uid>/clave", methods=["POST"])
@login_requerido
def cambiar_clave(uid):
    con = get_db()
    con.execute("UPDATE usuarios SET clave = ? WHERE id = ?", (hash_clave(request.form["nueva"]), uid))
    con.commit()
    flash("Contraseña actualizada")
    return redirect(url_for("recursos.perfil_de", uid=uid))
