"""Acceso a la base de datos SQLite."""
import hashlib
import json
import os
import sqlite3

from flask import current_app, g

BASE = os.path.dirname(os.path.abspath(__file__))


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
    return g.db


def cerrar_db(e=None):
    con = g.pop("db", None)
    if con is not None:
        con.close()


def hash_clave(clave):
    return hashlib.sha256(clave.encode()).hexdigest()


def init_db():
    """Crea las tablas y carga las cuentas de prueba si la base esta vacia."""
    con = get_db()
    with open(os.path.join(BASE, "schema.sql"), encoding="utf-8") as f:
        con.executescript(f.read())
    if con.execute("SELECT COUNT(*) FROM usuarios").fetchone()[0] == 0:
        ruta = os.path.join(BASE, "semilla.json")
        if not os.path.exists(ruta):
            ruta = os.path.join(BASE, "semilla.ejemplo.json")
        with open(ruta, encoding="utf-8") as f:
            semilla = json.load(f)
        for u in semilla["usuarios"]:
            con.execute(
                "INSERT INTO usuarios (usuario, nombre, correo, clave, rol) VALUES (?, ?, ?, ?, ?)",
                (u["usuario"], u["nombre"], u["correo"], hash_clave(u["clave"]), u["rol"]),
            )
        for n in semilla["notas"]:
            est = con.execute("SELECT id FROM usuarios WHERE usuario = ?", (n["estudiante"],)).fetchone()
            con.execute(
                "INSERT INTO notas (estudiante_id, materia, nota) VALUES (?, ?, ?)",
                (est["id"], n["materia"], n["nota"]),
            )
    con.commit()


def init_app(app):
    app.teardown_appcontext(cerrar_db)
    with app.app_context():
        init_db()
