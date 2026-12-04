"""Portal academico: gestion de usuarios y control de acceso por roles."""
import os
import secrets

from flask import Flask, g, render_template
from werkzeug.exceptions import HTTPException

import db
import seguridad
from admin import bp as admin_bp
from auth import bp as auth_bp
from recursos import bp as recursos_bp

BASE = os.path.dirname(os.path.abspath(__file__))

MENSAJES_ERROR = {
    400: "La solicitud no es válida.",
    403: "No tienes permiso para acceder a este recurso.",
    404: "La página solicitada no existe.",
    405: "Método no permitido.",
    413: "La solicitud es demasiado grande.",
    500: "Ocurrió un error interno. El incidente fue registrado.",
}


def clave_secreta():
    """La clave que firma las cookies nunca esta en el codigo: variable de entorno o archivo local 0600."""
    valor = os.environ.get("PORTAL_SECRET_KEY")
    if valor:
        return valor
    ruta = os.path.join(BASE, ".clave_secreta")
    if not os.path.exists(ruta):
        descriptor = os.open(ruta, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(descriptor, "w") as f:
            f.write(secrets.token_hex(32))
    with open(ruta, encoding="utf-8") as f:
        return f.read().strip()


def create_app(config=None):
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=clave_secreta(),
        DATABASE=os.path.join(BASE, "portal.db"),
        SESSION_COOKIE_HTTPONLY=True,                 # JavaScript no puede leer la cookie
        SESSION_COOKIE_SAMESITE="Lax",                # no viaja en peticiones POST de otros sitios
        SESSION_COOKIE_SECURE=os.environ.get("PORTAL_HTTPS") == "1",   # activar al publicar con HTTPS
        MAX_CONTENT_LENGTH=64 * 1024,
    )
    if config:
        app.config.update(config)

    db.init_app(app)
    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(recursos_bp)

    app.before_request(seguridad.control_de_acceso)

    @app.context_processor
    def contexto():
        return {"actual": g.get("usuario"), "csrf_token": seguridad.csrf_token}

    @app.after_request
    def cabeceras_de_seguridad(resp):
        resp.headers["Content-Security-Policy"] = "default-src 'self'; frame-ancestors 'none'; form-action 'self'"
        resp.headers["X-Content-Type-Options"] = "nosniff"
        resp.headers["X-Frame-Options"] = "DENY"
        resp.headers["Referrer-Policy"] = "no-referrer"
        if g.get("usuario") is not None:
            resp.headers["Cache-Control"] = "no-store"   # el boton Atras no muestra paginas tras cerrar sesion
        return resp

    @app.errorhandler(Exception)
    def manejar_error(error):
        """Fallo seguro: el usuario ve un mensaje generico; el detalle queda solo en el log del servidor."""
        codigo = error.code if isinstance(error, HTTPException) else 500
        if codigo == 500:
            app.logger.exception("Error no controlado")
        mensaje = MENSAJES_ERROR.get(codigo, "No se pudo completar la solicitud.")
        return render_template("error.html", codigo=codigo, mensaje=mensaje), codigo

    @app.route("/")
    def inicio():
        return render_template("inicio.html")

    return app


if __name__ == "__main__":
    create_app().run(host="127.0.0.1", port=5050, debug=False)
