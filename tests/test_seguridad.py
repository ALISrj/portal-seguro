"""Casos de prueba de seguridad del Portal Academico.

CP1 Autenticacion correcta      CP4 Validacion de entradas
CP2 Autenticacion incorrecta    CP5 Gestion de sesiones
CP3 Acceso no autorizado        CP6-CP7 Proteccion de credenciales y auditoria
"""
from conftest import CUENTAS, entrar, enviar, salir

INYECCION = "' OR '1'='1"


# ---------- CP1: autenticacion correcta ----------
def test_cp1_login_con_credenciales_validas(cliente):
    r = entrar(cliente, "estudiante1")
    assert r.status_code == 302 and r.headers["Location"].endswith("/")
    pagina = cliente.get("/").get_data(as_text=True)
    assert "Elena Estudiante" in pagina and "estudiante" in pagina


# ---------- CP2: autenticacion incorrecta ----------
def test_cp2_rechaza_clave_invalida(cliente):
    r = entrar(cliente, "estudiante1", "ClaveEquivocada1!")
    assert r.status_code in (200, 401)
    assert "Bienvenido" not in r.get_data(as_text=True)
    assert cliente.get("/portal").status_code == 302          # sigue sin sesion


def test_cp2_mensaje_no_revela_si_el_usuario_existe(cliente):
    existente = entrar(cliente, "estudiante1", "ClaveEquivocada1!").get_data(as_text=True)
    inexistente = entrar(cliente, "nadie", "ClaveEquivocada1!").get_data(as_text=True)
    assert "no existe" not in inexistente
    assert ("incorrect" in existente) == ("incorrect" in inexistente)


def test_cp2_bloqueo_tras_cinco_intentos_fallidos(cliente):
    for _ in range(5):
        entrar(cliente, "estudiante2", "ClaveEquivocada1!")
    r = entrar(cliente, "estudiante2")                        # clave correcta, cuenta bloqueada
    assert r.status_code != 302
    assert cliente.get("/portal").status_code == 302


# ---------- CP3: acceso no autorizado ----------
def test_cp3_estudiante_no_ve_gestion_de_usuarios(cliente):
    entrar(cliente, "estudiante1")
    assert cliente.get("/admin/usuarios").status_code == 403
    assert cliente.get("/admin/usuarios/1/editar").status_code == 403
    assert cliente.get("/admin/auditoria").status_code == 403


def test_cp3_estudiante_no_puede_crear_ni_elevar_usuarios(cliente, bd):
    entrar(cliente, "estudiante1")
    nuevo = {"usuario": "intruso", "nombre": "Intruso", "correo": "i@portal.test",
             "clave": "Intruso#2026utpl", "rol": "administrador"}
    assert cliente.post("/admin/usuarios/nuevo", data=nuevo).status_code == 403
    yo = bd("SELECT id FROM usuarios WHERE usuario = 'estudiante1'")[0]["id"]
    cliente.post(f"/admin/usuarios/{yo}/editar", data={"nombre": "Elena", "correo": "e@portal.test",
                                                       "rol": "administrador", "activo": "on"})
    assert bd("SELECT COUNT(*) c FROM usuarios WHERE usuario = 'intruso'")[0]["c"] == 0
    assert bd("SELECT rol FROM usuarios WHERE id = ?", (yo,))[0]["rol"] == "estudiante"


def test_cp3_estudiante_no_accede_al_sistema_de_notas(cliente, bd):
    entrar(cliente, "estudiante1")
    assert cliente.get("/notas").status_code == 403
    antes = bd("SELECT nota FROM notas WHERE id = 1")[0]["nota"]
    assert cliente.post("/notas/1", data={"nota": "10"}).status_code == 403
    assert bd("SELECT nota FROM notas WHERE id = 1")[0]["nota"] == antes


def test_cp3_no_se_puede_ver_ni_modificar_el_perfil_de_otro(cliente, bd):
    entrar(cliente, "estudiante1")
    r = cliente.get("/perfil/1")
    assert CUENTAS["admin"]["correo"] not in r.get_data(as_text=True)
    antes = bd("SELECT clave FROM usuarios WHERE id = 1")[0]["clave"]
    cliente.post("/perfil/1/clave", data={"nueva": "Tomada#2026utpl"})
    assert bd("SELECT clave FROM usuarios WHERE id = 1")[0]["clave"] == antes


def test_cp3_docente_si_accede_a_notas_pero_no_a_usuarios(cliente):
    entrar(cliente, "docente1")
    assert cliente.get("/notas").status_code == 200
    assert cliente.get("/admin/usuarios").status_code == 403


# ---------- CP4: validacion de entradas ----------
def test_cp4_inyeccion_sql_en_login_no_concede_acceso(cliente):
    for usuario, clave in [("admin'--", "x"), ("admin", INYECCION), (INYECCION, INYECCION),
                           ("' OR 1=1--", "x")]:
        r = entrar(cliente, usuario, clave)
        assert r.status_code != 302, f"acceso concedido con {usuario!r}"
        assert cliente.get("/portal").status_code == 302


def test_cp4_inyeccion_sql_en_busqueda_no_filtra_hashes(cliente, bd):
    entrar(cliente, "admin")
    carga = "zzz' UNION SELECT id, clave, clave, clave, rol, activo FROM usuarios--"
    r = cliente.get("/admin/usuarios", query_string={"q": carga})
    assert r.status_code == 200
    pagina = r.get_data(as_text=True)
    for fila in bd("SELECT clave FROM usuarios"):
        assert fila["clave"] not in pagina


def test_cp4_formulario_de_usuario_rechaza_datos_invalidos(cliente, bd):
    entrar(cliente, "admin")
    base = {"usuario": "nuevo1", "nombre": "Nuevo Uno", "correo": "nuevo1@portal.test",
            "clave": "Nuevo#2026utpl", "rol": "estudiante"}
    invalidos = [
        {"usuario": "<script>alert(1)</script>"},
        {"usuario": "a b; DROP TABLE usuarios"},
        {"nombre": "<img src=x onerror=alert(1)>"},
        {"correo": "no-es-un-correo"},
        {"rol": "superadmin"},
        {"clave": "123"},
    ]
    total = bd("SELECT COUNT(*) c FROM usuarios")[0]["c"]
    for cambio in invalidos:
        r = enviar(cliente, "/admin/usuarios/nuevo", {**base, **cambio})
        assert r.status_code in (200, 400), cambio
        assert "<script>alert(1)</script>" not in r.get_data(as_text=True)
    assert bd("SELECT COUNT(*) c FROM usuarios")[0]["c"] == total
    assert enviar(cliente, "/admin/usuarios/nuevo", base).status_code == 302   # el valido si entra


def test_cp4_cadenas_especiales_se_muestran_escapadas(cliente):
    entrar(cliente, "admin")
    r = cliente.get("/admin/usuarios", query_string={"q": "<script>alert(1)</script>"})
    pagina = r.get_data(as_text=True)
    assert "<script>alert(1)</script>" not in pagina
    assert "&lt;script&gt;" in pagina or r.status_code == 400


def test_cp4_nota_fuera_de_rango_se_rechaza(cliente, bd):
    entrar(cliente, "docente1")
    antes = bd("SELECT nota FROM notas WHERE id = 1")[0]["nota"]
    for valor in ["11", "-1", "abc", "9.5; DROP TABLE notas"]:
        enviar(cliente, "/notas/1", {"nota": valor}, formulario="/notas")
    assert bd("SELECT nota FROM notas WHERE id = 1")[0]["nota"] == antes


def test_cp4_peticion_sin_token_csrf_se_rechaza(cliente, bd):
    entrar(cliente, "docente1")
    antes = bd("SELECT nota FROM notas WHERE id = 1")[0]["nota"]
    r = cliente.post("/notas/1", data={"nota": "1"})          # sin token, como un sitio externo
    assert r.status_code == 400
    assert bd("SELECT nota FROM notas WHERE id = 1")[0]["nota"] == antes


# ---------- CP5: gestion de sesiones ----------
def test_cp5_sin_sesion_no_hay_acceso(cliente):
    for ruta in ["/", "/portal", "/notas", "/perfil", "/admin/usuarios"]:
        r = cliente.get(ruta)
        assert r.status_code == 302 and "/login" in r.headers["Location"], ruta


def test_cp5_tras_cerrar_sesion_no_hay_acceso(cliente):
    entrar(cliente, "docente1")
    assert cliente.get("/notas").status_code == 200
    salir(cliente)
    assert cliente.get("/notas").status_code == 302
    assert cliente.get("/portal").status_code == 302


def test_cp5_cookie_copiada_no_sirve_tras_cerrar_sesion(cliente):
    entrar(cliente, "docente1")
    copia = cliente.get_cookie("session").value               # un atacante copia la cookie
    salir(cliente)
    cliente.set_cookie("session", copia)                      # y la reutiliza despues
    assert cliente.get("/notas").status_code == 302


def test_cp5_cookie_de_sesion_protegida(cliente):
    r = entrar(cliente, "estudiante1")
    cookie = [c for c in r.headers.getlist("Set-Cookie") if c.startswith("session=")][0]
    assert "HttpOnly" in cookie and "SameSite" in cookie


def test_cp5_cuenta_desactivada_pierde_la_sesion_abierta(app, bd):
    estudiante, admin = app.test_client(), app.test_client()
    entrar(estudiante, "estudiante2")
    entrar(admin, "admin")
    uid = bd("SELECT id FROM usuarios WHERE usuario = 'estudiante2'")[0]["id"]
    enviar(admin, f"/admin/usuarios/{uid}/editar",
           {"nombre": "Esteban Estudiante", "correo": "estudiante2@portal.test", "rol": "estudiante"})
    assert estudiante.get("/portal").status_code == 302


# ---------- CP6: proteccion de credenciales ----------
def test_cp6_claves_almacenadas_con_hash_y_sal(bd):
    filas = {f["usuario"]: f["clave"] for f in bd("SELECT usuario, clave FROM usuarios")}
    for usuario, guardada in filas.items():
        assert CUENTAS[usuario]["clave"] not in guardada
    # estudiante1 y estudiante2 comparten clave: con sal, sus hashes deben diferir
    assert filas["estudiante1"] != filas["estudiante2"]


def test_cp6_los_errores_no_exponen_detalles_internos(cliente):
    r = entrar(cliente, "admin'", "x")
    pagina = r.get_data(as_text=True)
    assert r.status_code != 500
    assert "sqlite3" not in pagina and "Traceback" not in pagina


# ---------- CP7: registro de eventos ----------
def test_cp7_se_registran_accesos_y_denegaciones(cliente, bd):
    entrar(cliente, "estudiante1", "ClaveEquivocada1!")
    entrar(cliente, "estudiante1")
    cliente.get("/admin/usuarios")
    eventos = [f["evento"] for f in bd("SELECT evento FROM auditoria ORDER BY id")]
    assert "LOGIN_FALLIDO" in eventos and "LOGIN_OK" in eventos and "ACCESO_DENEGADO" in eventos
    volcado = " ".join(str(dict(f)) for f in bd("SELECT * FROM auditoria"))
    assert "ClaveEquivocada1!" not in volcado and CUENTAS["estudiante1"]["clave"] not in volcado
