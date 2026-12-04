"""Recursos protegidos: portal academico, notas y perfil (roles en seguridad.PERMISOS)."""
from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for

from claves import errores_de_politica, hash_clave, verificar_clave
from db import get_db
from seguridad import auditar, cerrar_sesiones_de, validar_nota

bp = Blueprint("recursos", __name__)


def _listar_notas():
    return get_db().execute(
        "SELECT n.id, u.nombre, n.materia, n.nota FROM notas n "
        "JOIN usuarios u ON u.id = n.estudiante_id ORDER BY u.nombre, n.materia"
    ).fetchall()


@bp.route("/portal")
def portal():
    notas = []
    if g.usuario["rol"] == "estudiante":
        # el identificador sale de la sesion del servidor, nunca de la URL ni del formulario
        notas = get_db().execute(
            "SELECT materia, nota FROM notas WHERE estudiante_id = ?", (g.usuario["id"],)
        ).fetchall()
    return render_template("portal.html", notas=notas)


@bp.route("/notas")
def notas():
    return render_template("notas.html", notas=_listar_notas(), errores=[])


@bp.route("/notas/<int:nid>", methods=["POST"])
def editar_nota(nid):
    con = get_db()
    fila = con.execute("SELECT nota FROM notas WHERE id = ?", (nid,)).fetchone()
    if fila is None:
        abort(404)
    valor = validar_nota(request.form.get("nota", ""))
    if valor is None:
        errores = ["La nota debe ser un número entre 0 y 10 con máximo dos decimales."]
        return render_template("notas.html", notas=_listar_notas(), errores=errores), 400
    con.execute("UPDATE notas SET nota = ? WHERE id = ?", (valor, nid))
    con.commit()
    auditar("NOTA_MODIFICADA", "PERMITIDO", f"nota {nid}: {fila['nota']} -> {valor}")
    flash("Nota actualizada.")
    return redirect(url_for("recursos.notas"))


@bp.route("/perfil")
def perfil():
    return render_template("perfil.html", u=g.usuario, errores=[])


@bp.route("/perfil/clave", methods=["POST"])
def cambiar_clave():
    con = get_db()
    guardada = con.execute("SELECT clave FROM usuarios WHERE id = ?", (g.usuario["id"],)).fetchone()["clave"]
    nueva = request.form.get("nueva", "")
    errores = []
    if not verificar_clave(guardada, request.form.get("actual", "")):
        errores.append("La contraseña actual no es correcta.")
    if nueva != request.form.get("confirmar", ""):
        errores.append("La confirmación no coincide con la nueva contraseña.")
    errores += errores_de_politica(nueva)
    if errores:
        auditar("CLAVE_CAMBIADA", "DENEGADO", "validacion fallida")
        return render_template("perfil.html", u=g.usuario, errores=errores), 400
    con.execute("UPDATE usuarios SET clave = ? WHERE id = ?", (hash_clave(nueva), g.usuario["id"]))
    con.commit()
    cerrar_sesiones_de(g.usuario["id"], excepto_actual=True)
    auditar("CLAVE_CAMBIADA", "PERMITIDO")
    flash("Contraseña actualizada. Las demás sesiones abiertas fueron cerradas.")
    return redirect(url_for("recursos.perfil"))
