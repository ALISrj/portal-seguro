import json
import os
import re
import sqlite3
import sys

import pytest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)

from app import create_app  # noqa: E402

with open(os.path.join(RAIZ, "semilla.ejemplo.json"), encoding="utf-8") as f:
    CUENTAS = {u["usuario"]: u for u in json.load(f)["usuarios"]}


@pytest.fixture
def app(tmp_path):
    return create_app({"TESTING": True, "DATABASE": str(tmp_path / "prueba.db")})


@pytest.fixture
def cliente(app):
    return app.test_client()


@pytest.fixture
def bd(app):
    """Lectura directa de la base, para verificar lo que realmente se guardo."""
    def consultar(sql, params=()):
        con = sqlite3.connect(app.config["DATABASE"])
        con.row_factory = sqlite3.Row
        try:
            return con.execute(sql, params).fetchall()
        finally:
            con.close()
    return consultar


def token_csrf(cliente, ruta):
    """Lee el token anti-CSRF del formulario, si la pagina lo incluye."""
    html = cliente.get(ruta).get_data(as_text=True)
    m = re.search(r'name="csrf_token" value="([^"]+)"', html)
    return m.group(1) if m else None


def enviar(cliente, ruta, datos, formulario=None):
    """POST como lo haria el navegador: primero carga el formulario y toma su token."""
    datos = dict(datos)
    token = token_csrf(cliente, formulario or ruta)
    if token:
        datos["csrf_token"] = token
    return cliente.post(ruta, data=datos)


def entrar(cliente, usuario, clave=None):
    clave = CUENTAS[usuario]["clave"] if clave is None else clave
    return enviar(cliente, "/login", {"usuario": usuario, "clave": clave})


def salir(cliente):
    r = enviar(cliente, "/logout", {}, formulario="/")
    if r.status_code == 405:          # version que cierra sesion por GET
        r = cliente.get("/logout")
    return r
