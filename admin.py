"""Gestion de usuarios y bitacora de auditoria (solo administrador, ver seguridad.PERMISOS)."""
import time

from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for

from claves import hash_clave
from db import get_db
from seguridad import ROLES, auditar, cerrar_sesiones_de, validar_datos_usuario

bp = Blueprint("admin", __name__, url_prefix="/admin")

@bp.route("/usuarios")
def usuarios():
    q = request.args.get("q", "").strip()
    errores = []
    if len(q) > 50:
        errores.append("La búsqueda admite como máximo 50 caracteres.")
        q = ""
    # la clave nunca se selecciona; el texto buscado viaja siempre como parametro
    patron = "%" + q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
    filas = get_db().execute(
        "SELECT id, usuario, nombre, correo, rol, activo, bloqueado_hasta > ? AS bloqueado FROM usuarios "
        "WHERE usuario LIKE ? ESCAPE '\\' OR nombre LIKE ? ESCAPE '\\' ORDER BY usuario",
        (time.time(), patron, patron),
    ).fetchall()
    return render_template("admin_usuarios.html", usuarios=filas, q=q, errores=errores)


@bp.route("/usuarios/nuevo", methods=["GET", "POST"])
def nuevo():
    errores = []
    if request.method == "POST":
        datos, errores = validar_datos_usuario(request.form, nuevo=True)
        con = get_db()
        if not errores and con.execute("SELECT 1 FROM usuarios WHERE usuario = ?", (datos["usuario"],)).fetchone():
            errores.append("Ese nombre de usuario ya está en uso.")
        if not errores:
            con.execute(
                "INSERT INTO usuarios (usuario, nombre, correo, clave, rol) VALUES (?, ?, ?, ?, ?)",
                (datos["usuario"], datos["nombre"], datos["correo"], hash_clave(datos["clave"]), datos["rol"]),
            )
            con.commit()
            auditar("USUARIO_CREADO", "PERMITIDO", f"{datos['usuario']} con rol {datos['rol']}")
            flash("Usuario creado.")
            return redirect(url_for("admin.usuarios"))
    return render_template("admin_usuario_form.html", u=None, roles=ROLES, errores=errores,
                           form=request.form), (400 if errores else 200)


@bp.route("/usuarios/<int:uid>/editar", methods=["GET", "POST"])
def editar(uid):
    con = get_db()
    u = con.execute("SELECT id, usuario, nombre, correo, rol, activo FROM usuarios WHERE id = ?", (uid,)).fetchone()
    if u is None:
        abort(404)
    errores = []
    if request.method == "POST":
        datos, errores = validar_datos_usuario(request.form, nuevo=False)
        activo = 1 if request.form.get("activo") else 0
        if uid == g.usuario["id"] and (not activo or datos["rol"] != "administrador"):
            errores.append("No puedes desactivar tu propia cuenta ni quitarte el rol de administrador.")
        if not errores:
            con.execute(
                "UPDATE usuarios SET nombre = ?, correo = ?, rol = ?, activo = ?, "
                "intentos_fallidos = 0, bloqueado_hasta = 0 WHERE id = ?",
                (datos["nombre"], datos["correo"], datos["rol"], activo, uid),
            )
            con.commit()
            if datos["rol"] != u["rol"] or activo != u["activo"]:
                cerrar_sesiones_de(uid)               # el cambio de privilegios aplica de inmediato
            auditar("USUARIO_MODIFICADO", "PERMITIDO",
                    f"{u['usuario']}: rol {u['rol']}->{datos['rol']}, activo {u['activo']}->{activo}")
            flash("Usuario actualizado.")
            return redirect(url_for("admin.usuarios"))
    return render_template("admin_usuario_form.html", u=u, roles=ROLES, errores=errores,
                           form=request.form), (400 if errores else 200)


@bp.route("/auditoria")
def auditoria():
    filas = get_db().execute(
        "SELECT fecha, usuario, ip, evento, resultado, detalle FROM auditoria ORDER BY id DESC LIMIT 200"
    ).fetchall()
    return render_template("admin_auditoria.html", eventos=filas)
