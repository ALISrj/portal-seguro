"""Portal academico: gestion de usuarios y control de acceso por roles."""
from flask import Flask, redirect, render_template, session, url_for

import db
from admin import bp as admin_bp
from auth import bp as auth_bp
from recursos import bp as recursos_bp


def create_app(config=None):
    app = Flask(__name__)
    app.secret_key = "clave-secreta-portal"
    app.config["DATABASE"] = "portal.db"
    if config:
        app.config.update(config)

    db.init_app(app)
    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(recursos_bp)

    @app.context_processor
    def usuario_actual():
        if "usuario_id" in session:
            return {"actual": {"id": session["usuario_id"], "usuario": session["usuario"],
                               "nombre": session["nombre"], "rol": session["rol"]}}
        return {"actual": None}

    @app.route("/")
    def inicio():
        if "usuario_id" not in session:
            return redirect(url_for("auth.login"))
        return render_template("inicio.html")

    return app


if __name__ == "__main__":
    app = create_app()
    app.run(host="0.0.0.0", port=5000, debug=True)
