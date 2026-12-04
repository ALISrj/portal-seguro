"""Genera las capturas de evidencia con un navegador real (Chrome sin ventana).

Uso: python evidencias/capturar.py v2 http://127.0.0.1:5050
     python evidencias/capturar.py v1 http://127.0.0.1:5051
La franja oscura superior la añade este script para dejar constancia de la URL y el codigo HTTP.
"""
import json
import os
import sys

from playwright.sync_api import sync_playwright

VERSION, BASE = sys.argv[1], sys.argv[2]
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SALIDA = os.path.join(RAIZ, "evidencias", "capturas")
with open(os.path.join(RAIZ, "semilla.ejemplo.json"), encoding="utf-8") as f:
    CLAVES = {u["usuario"]: u["clave"] for u in json.load(f)["usuarios"]}

FRANJA = """(texto) => {
  const d = document.createElement('div');
  d.textContent = texto;
  Object.assign(d.style, {background:'#111', color:'#9fe870', font:'13px Menlo, monospace',
                          padding:'6px 12px', whiteSpace:'pre-wrap'});
  document.body.prepend(d);
}"""


def foto(page, nombre, nota, estado=None, completa=False):
    texto = f"[{VERSION}] {nota}\nURL final: {page.url}" + (f"   HTTP {estado}" if estado else "")
    page.evaluate(FRANJA, texto)
    page.screenshot(path=os.path.join(SALIDA, f"{VERSION}_{nombre}.png"), full_page=completa)
    print("captura", nombre, estado)


def ir(page, ruta):
    r = page.goto(BASE + ruta)
    return r.status if r else None


def llenar_login(page, usuario, clave):
    ir(page, "/login")
    page.fill("#usuario", usuario)
    page.fill("#clave", clave)


def entrar(page, usuario, clave=None):
    llenar_login(page, usuario, CLAVES[usuario] if clave is None else clave)
    with page.expect_navigation() as nav:
        page.click("main button[type=submit]")
    return nav.value.status


def salir(page):
    if page.locator("header form button").count():
        page.click("header form button")
    else:
        page.click("text=Cerrar sesión")
    page.wait_for_load_state()


def v2(page, ctx):
    # CP1
    llenar_login(page, "estudiante1", CLAVES["estudiante1"])
    foto(page, "cp1a_formulario", "CP1: credenciales validas de estudiante1 antes de enviar")
    with page.expect_navigation() as nav:
        page.click("main button[type=submit]")
    foto(page, "cp1b_inicio", "CP1: sesion iniciada, el menu muestra solo lo permitido al rol estudiante", nav.value.status)
    # CP3
    for ruta, n in [("/admin/usuarios", "cp3a_admin_403"), ("/notas", "cp3b_notas_403")]:
        e = ir(page, ruta)
        foto(page, n, f"CP3: estudiante1 escribe {ruta} directamente en el navegador", e)
    e = ir(page, "/perfil/1")
    foto(page, "cp3c_perfil_ajeno", "CP3: estudiante1 intenta ver el perfil con id 1 (administrador)", e)
    # CP5
    galletas = ctx.cookies()
    salir(page)
    e = ir(page, "/portal")
    foto(page, "cp5a_tras_logout", "CP5: tras cerrar sesion se pide /portal y el sistema redirige al login", e)
    ctx.add_cookies(galletas)
    e = ir(page, "/portal")
    foto(page, "cp5b_cookie_reutilizada", "CP5: se restaura la cookie copiada antes del logout y se pide /portal", e)
    ctx.clear_cookies()
    # CP2
    e = entrar(page, "estudiante1", "ClaveEquivocada1!")
    foto(page, "cp2a_clave_invalida", "CP2: estudiante1 con contraseña incorrecta", e)
    e = entrar(page, "usuario.fantasma", "ClaveEquivocada1!")
    foto(page, "cp2b_usuario_inexistente", "CP2: usuario inexistente, mismo mensaje (no revela si la cuenta existe)", e)
    for _ in range(5):
        entrar(page, "estudiante2", "ClaveEquivocada1!")
    e = entrar(page, "estudiante2")
    foto(page, "cp2c_bloqueo", "CP2: tras 5 fallos, estudiante2 usa su clave CORRECTA y sigue bloqueado", e)
    # CP4
    e = entrar(page, "admin'--", "x")
    foto(page, "cp4a_sqli_login", "CP4: inyeccion SQL en el login, usuario = admin'--", e)
    e = entrar(page, "admin", "' OR '1'='1")
    foto(page, "cp4b_sqli_clave", "CP4: inyeccion SQL en la contraseña = ' OR '1'='1", e)
    entrar(page, "admin")
    e = ir(page, "/admin/usuarios?q=' UNION SELECT clave FROM usuarios--")
    foto(page, "cp4c_sqli_busqueda", "CP4: UNION SELECT en la busqueda; se trata como texto y no devuelve filas", e)
    e = ir(page, "/admin/usuarios?q=<script>alert(1)</script>")
    foto(page, "cp4d_xss_escapado", "CP4: <script> en la busqueda se muestra como texto, no se ejecuta", e)
    ir(page, "/admin/usuarios/nuevo")
    page.fill("#usuario", "<script>alert(1)")
    page.fill("#nombre", "Robert'); DROP TABLE usuarios;--")
    page.fill("#correo", "no-es-un-correo")
    page.fill("#clave", "123")
    with page.expect_navigation() as nav:
        page.click("main button[type=submit]")
    foto(page, "cp4e_formulario_invalido", "CP4: alta de usuario con datos invalidos y cadenas especiales", nav.value.status, completa=True)
    e = ir(page, "/admin/usuarios")
    foto(page, "admin_usuarios", "Administrador: gestion de usuarios (estudiante2 aparece bloqueado)", e)
    e = ir(page, "/admin/auditoria")
    foto(page, "auditoria", "Bitacora de auditoria con los eventos de todas las pruebas anteriores", e, completa=True)
    salir(page)
    entrar(page, "docente1")
    e = ir(page, "/notas")
    foto(page, "docente_notas", "Docente: sistema administrativo de notas (permitido a su rol)", e)
    page.fill("tr:nth-child(2) input[name=nota]", "15")
    with page.expect_navigation() as nav:
        page.click("tr:nth-child(2) button")
    foto(page, "cp4f_nota_invalida", "CP4: docente intenta guardar una nota de 15", nav.value.status)


def v1(page, ctx):
    e = entrar(page, "admin'--", "x")
    foto(page, "h1_sqli_login", "H1: usuario = admin'-- y cualquier contraseña: entra como administrador", e)
    salir(page)
    entrar(page, "estudiante1")
    e = ir(page, "/admin/usuarios")
    foto(page, "h3_estudiante_en_admin", "H3: estudiante1 escribe /admin/usuarios y accede a la gestion de usuarios", e)
    e = ir(page, "/admin/usuarios?q=zzz' UNION SELECT id,usuario,clave,correo,rol,activo FROM usuarios--")
    foto(page, "h1_sqli_union", "H1+H2: UNION SELECT en la busqueda vuelca los hashes SHA-256 en la columna Nombre", e)
    e = ir(page, "/perfil/1")
    foto(page, "h3_perfil_ajeno", "H3: estudiante1 abre /perfil/1 y puede cambiar la clave del administrador", e)
    galletas = ctx.cookies()
    salir(page)
    ctx.add_cookies(galletas)
    e = ir(page, "/portal")
    foto(page, "h4_cookie_reutilizada", "H4: la cookie copiada antes del logout sigue dando acceso", e)
    ctx.clear_cookies()
    e = entrar(page, "nadie", "x")
    foto(page, "h7_enumeracion", "H7: el mensaje revela que el usuario no existe", e)


with sync_playwright() as p:
    nav = p.chromium.launch(channel="chrome", headless=True)
    ctx = nav.new_context(viewport={"width": 1100, "height": 640}, locale="es-EC")
    page = ctx.new_page()
    (v2 if VERSION == "v2" else v1)(page, ctx)
    nav.close()
