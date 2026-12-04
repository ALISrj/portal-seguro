"""Graba las escenas del video demostrativo (sin voz) manejando la aplicacion real en Chrome.

Uso: .venv/bin/python video/grabar.py
Salida: video/portal_demo_sin_voz.mp4 y video/tiempos.txt
La barra de direcciones y el cursor rojo se dibujan sobre la pagina porque Chrome se ejecuta sin ventana.
"""
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time

import pymupdf
from playwright.sync_api import sync_playwright

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
ESC = os.path.join(AQUI, "escenas")
sys.path.insert(0, RAIZ)
from app import create_app  # noqa: E402

PUERTO = 5055
ESCALA = float(os.environ.get("ESCALA", "1"))   # ESCALA=0.1 para un ensayo rapido
BASE = f"http://127.0.0.1:{PUERTO}"
with open(os.path.join(RAIZ, "semilla.ejemplo.json"), encoding="utf-8") as f:
    CLAVES = {u["usuario"]: u["clave"] for u in json.load(f)["usuarios"]}

# (nombre, duracion en segundos) segun informe/guion_narracion.md
BLOQUES = [("1. Presentacion", 28), ("2. Arquitectura", 44), ("3. Funcionamiento por rol", 60),
           ("4. Acceso no autorizado", 44), ("5. Entradas maliciosas", 48), ("6. Sesiones", 32),
           ("7. Validacion y auditoria", 59), ("8. Revision de codigo", 40), ("9. Cierre", 20)]
RITMO = 0.8   # las pausas internas se acortan en la misma proporcion que los bloques

DECORADO = r"""
(() => {
  const listo = () => {
    if (location.protocol === 'file:' || document.getElementById('__bar')) return;
    const bar = document.createElement('div'); bar.id = '__bar';
    Object.assign(bar.style, {position:'fixed', top:'0', left:'0', right:'0', height:'42px', background:'#dee1e6',
      display:'flex', alignItems:'center', padding:'0 16px', zIndex:'99998', boxSizing:'border-box',
      borderBottom:'1px solid #b9bcc2'});
    const pill = document.createElement('div'); pill.id = '__url';
    Object.assign(pill.style, {background:'#fff', borderRadius:'16px', padding:'7px 18px',
      font:'15px -apple-system, Helvetica, Arial', color:'#202124', flex:'1'});
    pill.textContent = location.href.replace('http://', '');
    bar.appendChild(pill); document.documentElement.appendChild(bar);
    document.body.style.marginTop = '42px';
    const cur = document.createElement('div'); cur.id = '__cur';
    Object.assign(cur.style, {position:'fixed', width:'18px', height:'18px', borderRadius:'50%',
      background:'rgba(230,60,40,.6)', border:'2px solid #fff', boxShadow:'0 0 4px rgba(0,0,0,.6)',
      zIndex:'99999', pointerEvents:'none', transform:'translate(-50%,-50%)',
      left:(sessionStorage.__cx || 640) + 'px', top:(sessionStorage.__cy || 400) + 'px'});
    document.documentElement.appendChild(cur);
    addEventListener('mousemove', e => { cur.style.left = e.clientX + 'px'; cur.style.top = e.clientY + 'px';
      sessionStorage.__cx = e.clientX; sessionStorage.__cy = e.clientY; }, true);
  };
  if (document.body) listo(); else addEventListener('DOMContentLoaded', listo);
})();
"""

ESTILO = """<meta charset="utf-8"><style>
html,body{margin:0;height:100%;font-family:-apple-system,Helvetica,Arial,sans-serif}
.centro{height:100%;display:flex;align-items:center;justify-content:center;flex-direction:column}
.gris{background:#3a3f47}.blanco{background:#fff}
.hoja{height:94%;box-shadow:0 6px 30px rgba(0,0,0,.5)}
h1{font-size:26px;margin:0 0 14px;color:#12355b}
.ed{background:#1e1e1e;color:#d4d4d4;font:15px/1.55 Menlo,monospace;padding:0 0 600px}
.ed .tit{background:#2d2d2d;color:#ccc;padding:8px 18px;font:13px -apple-system;position:sticky;top:0}
.ed .l{white-space:pre;padding:0 18px}.ed .n{color:#6e7681;display:inline-block;width:38px}
.ed .res{background:#264f78}
.term{background:#0c0c0c;color:#e6e6e6;font:15px/1.5 Menlo,monospace;min-height:100%;padding:16px 20px;box-sizing:border-box}
.term .p{color:#7ee787}.term .mas{color:#7ee787}.term .menos{color:#ff7b72}.term .az{color:#79c0ff}.term pre{margin:0;white-space:pre-wrap;font:inherit}
table.ck{border-collapse:collapse;font-size:17px}table.ck td,table.ck th{border:1px solid #c4cad3;padding:10px 16px;text-align:left}
table.ck th{background:#eef2f7}.si{color:#1d5a2c;font-weight:700}code{font-family:Menlo,monospace}
</style>"""


def escribir(nombre, cuerpo, clase=""):
    ruta = os.path.join(ESC, nombre)
    with open(ruta, "w", encoding="utf-8") as f:
        f.write(f"<!doctype html><html lang='es'><head>{ESTILO}</head><body class='{clase}'>{cuerpo}</body></html>")
    return "file://" + ruta


def preparar_escenas():
    pdf = pymupdf.open(os.path.join(RAIZ, "informe", "Informe_Revision_de_Codigo_Portal_Academico.pdf"))
    pdf[0].get_pixmap(dpi=130).save(os.path.join(ESC, "portada.png"))
    for pagina in pdf:
        marca = pagina.search_for("4.2 Resumen de hallazgos")
        fin = pagina.search_for("4.3 H1")
        if marca and fin and fin[0].y0 - marca[0].y1 < 60:
            continue    # pagina del indice: el titulo y "4.3 H1" estan seguidos
        if marca:
            y1 = fin[0].y0 - 6 if fin else pagina.rect.y1 - 50
            recorte = pymupdf.Rect(50, marca[0].y0 - 8, pagina.rect.x1 - 50, y1)
            pagina.get_pixmap(dpi=170, clip=recorte).save(os.path.join(ESC, "hallazgos.png"))
            break
    esc = {}
    esc["portada"] = escribir("portada.html", "<div class='centro'><img class='hoja' src='portada.png'></div>", "gris")
    esc["hallazgos"] = escribir("hallazgos.html", "<div class='centro'><img style='max-height:96%;max-width:96%' src='hallazgos.png'></div>", "blanco")
    informe = open(os.path.join(RAIZ, "informe", "informe.html"), encoding="utf-8").read()
    svg = re.search(r"<svg.*?</svg>", informe, re.S).group(0).replace('width="100%"', 'style="height:600px"')
    esc["diagrama"] = escribir("diagrama.html", f"<div class='centro'><h1>Arquitectura del Portal Académico</h1>{svg}</div>", "blanco")
    lineas = open(os.path.join(RAIZ, "seguridad.py"), encoding="utf-8").read().split("\n")
    filas = []
    for i, l in enumerate(lineas, 1):
        ancla = ' id="permisos"' if l.startswith("# ---- Politica RBAC") else (' id="control"' if l.startswith("# ---------------- Punto unico") else "")
        res = " res" if ("PERMISOS.get(endpoint" in l or "denegacion" in l.lower() and "Lo que no" in l) else ""
        filas.append(f'<div class="l{res}"{ancla}><span class="n">{i}</span>{html.escape(l) or " "}</div>')
    esc["codigo"] = escribir("codigo.html", "<div class='ed'><div class='tit'>seguridad.py — portal-seguro</div>" + "".join(filas) + "</div>")
    esc["terminal"] = escribir("terminal.html", "<div class='term'><pre id='t'></pre></div>")
    return esc


def ejecutar(cmd):
    r = subprocess.run(cmd, cwd=RAIZ, capture_output=True, text=True)
    return (r.stdout + r.stderr).rstrip()


class Reloj:
    def __init__(self, page):
        self.page, self.t0, self.marcas, self.limite = page, time.monotonic(), [], 0

    def ahora(self):
        return time.monotonic() - self.t0

    def empezar(self, nombre, dur):
        self.marcas.append((self.ahora(), nombre))
        self.limite = self.ahora() + dur * ESCALA
        print(f"{self.ahora():6.1f}s  {nombre}", flush=True)

    def queda(self):
        return max(0.0, self.limite - self.ahora())

    def esperar_fin(self):
        self.page.wait_for_timeout(int(self.queda() * 1000))


def pausa(page, s):
    page.wait_for_timeout(int(s * 1000 * ESCALA * RITMO))


def clic(page, selector, antes=0.35):
    loc = page.locator(selector).first
    loc.scroll_into_view_if_needed()
    c = loc.bounding_box()
    page.mouse.move(c["x"] + c["width"] / 2, c["y"] + c["height"] / 2, steps=28)
    pausa(page, antes)
    page.mouse.click(c["x"] + c["width"] / 2, c["y"] + c["height"] / 2)


def escribir_en(page, selector, texto, ritmo=55):
    clic(page, selector, 0.15)
    page.keyboard.type(texto, delay=ritmo)


def ir(page, ruta, ritmo=45):
    """Simula escribir la direccion en la barra y pulsar Enter."""
    destino = f"127.0.0.1:{PUERTO}{ruta}"
    for i in range(len(f"127.0.0.1:{PUERTO}"), len(destino) + 1):
        page.evaluate("t => { const u = document.getElementById('__url'); if (u) u.textContent = t; }", destino[:i])
        pausa(page, ritmo / 1000)
    pausa(page, 0.4)
    page.goto(BASE + ruta)


def entrar(page, usuario, clave=None, ritmo=55):
    if "/login" not in page.url:
        page.goto(BASE + "/login")
    escribir_en(page, "#usuario", usuario, ritmo)
    escribir_en(page, "#clave", CLAVES[usuario] if clave is None else clave, ritmo)
    with page.expect_navigation():
        clic(page, "main button[type=submit]")


def salir(page):
    with page.expect_navigation():
        clic(page, "header form button")


def terminal(page, comando, salida, ritmo=45):
    js = "([c, s]) => { const t = document.getElementById('t'); t.innerHTML += c; if (s) window.scrollTo(0, document.body.scrollHeight); }"
    page.evaluate(js, ['<span class="p">portal-seguro $</span> ', False])
    for ch in comando:
        page.evaluate(js, [html.escape(ch), False])
        pausa(page, ritmo / 1000)
    pausa(page, 0.5)
    lineas = []
    for l in salida.split("\n"):
        e = html.escape(l)
        if l.startswith("+") and not l.startswith("+++"):
            e = f'<span class="mas">{e}</span>'
        elif l.startswith("-") and not l.startswith("---"):
            e = f'<span class="menos">{e}</span>'
        elif l.startswith("@@") or "PASSED" in l or " passed" in l:
            e = f'<span class="az">{e}</span>' if l.startswith("@@") else e.replace("PASSED", '<span class="mas">PASSED</span>')
        lineas.append(e)
    page.evaluate(js, ["\n" + "\n".join(lineas) + "\n\n", True])


def grabar(page, ctx, esc):
    r = Reloj(page)
    B = iter(BLOQUES)

    # ---- 1. Presentacion ----
    r.empezar(*next(B))
    page.goto(esc["portada"]); pausa(page, 14)
    page.goto(BASE + "/login")
    page.mouse.move(640, 300, steps=30)
    r.esperar_fin()

    # ---- 2. Arquitectura ----
    r.empezar(*next(B))
    page.goto(esc["diagrama"]); pausa(page, 22)
    page.goto(esc["codigo"])
    page.evaluate("document.getElementById('permisos').scrollIntoView({block:'start'}); window.scrollBy(0, -50)")
    pausa(page, 15)
    page.evaluate("const y = document.getElementById('control').getBoundingClientRect().top + scrollY - 50; window.scrollTo({top: y, behavior: 'smooth'})")
    r.esperar_fin()

    # ---- 3. Funcionamiento por rol ----
    r.empezar(*next(B))
    page.goto(BASE + "/login")
    entrar(page, "admin"); pausa(page, 3)
    with page.expect_navigation():
        clic(page, "header nav >> text=Usuarios")
    pausa(page, 2)
    with page.expect_navigation():
        clic(page, "text=Nuevo usuario")
    escribir_en(page, "#usuario", "mgarcia", 45)
    escribir_en(page, "#nombre", "María García", 45)
    escribir_en(page, "#correo", "mgarcia@portal.test", 40)
    escribir_en(page, "#clave", "Docente#2026nueva", 40)
    page.select_option("#rol", "docente"); pausa(page, 1)
    with page.expect_navigation():
        clic(page, "main button[type=submit]")
    pausa(page, 3)
    with page.expect_navigation():
        clic(page, "tr:has-text('mgarcia') >> text=Editar")
    clic(page, "#rol"); pausa(page, 2.5)
    page.keyboard.press("Escape")
    salir(page)
    entrar(page, "docente1", ritmo=45); pausa(page, 2)
    with page.expect_navigation():
        clic(page, "header nav >> text=Sistema administrativo")
    pausa(page, 2)
    campo = "tr:nth-child(2) input[name=nota]"
    clic(page, campo); page.keyboard.press("Meta+A"); page.keyboard.type("9.2", delay=120)
    with page.expect_navigation():
        clic(page, "tr:nth-child(2) button")
    pausa(page, 2.5)
    salir(page)
    entrar(page, "estudiante1", ritmo=45); pausa(page, 1.5)
    with page.expect_navigation():
        clic(page, "header nav >> text=Portal académico")
    page.mouse.move(820, 620, steps=25)   # que el cursor no tape el menu durante el bloque 4
    r.esperar_fin()

    # ---- 4. Acceso no autorizado ----
    r.empezar(*next(B))
    pausa(page, 4)
    ir(page, "/admin/usuarios"); pausa(page, 10)
    ir(page, "/notas"); pausa(page, 8)
    ir(page, "/perfil/1"); pausa(page, 10)
    ir(page, "/perfil")
    r.esperar_fin()

    # ---- 5. Entradas maliciosas ----
    r.empezar(*next(B))
    salir(page); pausa(page, 2)
    entrar(page, "admin'--", "x", ritmo=160); pausa(page, 13)
    for _ in range(5):
        entrar(page, "estudiante2", "ClaveMala1!", ritmo=22); pausa(page, 0.8)
    pausa(page, 1.5)
    entrar(page, "estudiante2", ritmo=45)
    r.esperar_fin()

    # ---- 6. Sesiones ----
    r.empezar(*next(B))
    entrar(page, "estudiante1", ritmo=45); pausa(page, 2)
    c = [k for k in ctx.cookies() if k["name"] == "session"][0]
    filas = "".join(f"<tr><th>{a}</th><td>{b}</td></tr>" for a, b in [
        ("Nombre", "<code>session</code>"),
        ("Valor", f"<code>{html.escape(c['value'][:44])}…</code> (datos firmados por el servidor)"),
        ("Dominio", c["domain"]),
        ("HttpOnly", f"<span class='si'>{'Sí' if c['httpOnly'] else 'No'}</span> — JavaScript no puede leerla"),
        ("SameSite", f"<span class='si'>{c['sameSite']}</span> — no viaja en POST de otros sitios"),
        ("Contenido", "Token de sesión y token anti-CSRF, ambos aleatorios; el usuario y el rol están en el servidor")])
    url = escribir("cookie.html", f"<div class='centro'><h1>Cookie de sesión leída del navegador</h1><table class='ck'>{filas}</table></div>", "blanco")
    page.goto(url); pausa(page, 12)
    page.goto(BASE + "/portal"); pausa(page, 2)
    salir(page); pausa(page, 2)
    ir(page, "/portal")
    r.esperar_fin()

    # ---- 7. Auditoria ----
    r.empezar(*next(B))
    entrar(page, "admin", ritmo=40); pausa(page, 1)
    with page.expect_navigation():
        clic(page, "header nav >> text=Usuarios")
    pausa(page, 1.5)
    with page.expect_navigation():
        clic(page, "text=Nuevo usuario")
    escribir_en(page, "#usuario", "<script>alert(1)", 40)
    escribir_en(page, "#nombre", "Robert'); DROP TABLE usuarios;--", 35)
    escribir_en(page, "#correo", "no-es-un-correo", 40)
    escribir_en(page, "#clave", "123", 90)
    with page.expect_navigation():
        clic(page, "main button[type=submit]")
    pausa(page, 14)
    with page.expect_navigation():
        clic(page, "header nav >> text=Auditoría")
    pausa(page, 4)
    page.evaluate("window.scrollTo({top: 520, behavior: 'smooth'})"); pausa(page, 5)
    page.evaluate("window.scrollTo({top: 1100, behavior: 'smooth'})"); pausa(page, 5)
    page.evaluate("window.scrollTo({top: 0, behavior: 'smooth'})"); pausa(page, 2)
    with page.expect_navigation():
        clic(page, "header nav >> text=Usuarios")
    pausa(page, 3)
    with page.expect_navigation():
        clic(page, "tr:has-text('estudiante2') >> text=Editar")
    pausa(page, 1.5)
    with page.expect_navigation():
        clic(page, "main button[type=submit]")
    r.esperar_fin()

    # ---- 8. Revision de codigo ----
    r.empezar(*next(B))
    registro, diff, pruebas = esc["salidas"]
    page.goto(esc["terminal"]); pausa(page, 1)
    terminal(page, "git log --oneline", registro); pausa(page, 11)
    terminal(page, "git diff v1 f7e6e95 -- auth.py", diff); pausa(page, 17)
    terminal(page, "pytest -q", pruebas)
    r.esperar_fin()

    # ---- 9. Cierre ----
    r.empezar(*next(B))
    page.goto(esc["hallazgos"])
    r.esperar_fin()
    r.marcas.append((r.ahora(), "FIN"))
    return r.marcas


def main():
    tmp = tempfile.mkdtemp(prefix="portal_video_")
    app = create_app({"DATABASE": os.path.join(tmp, "video.db")})
    threading.Thread(target=lambda: app.run(port=PUERTO), daemon=True).start()
    time.sleep(1.5)
    esc = preparar_escenas()
    # Las salidas del bloque 8 se calculan antes de grabar (pytest tarda ~5 s y retrasaba la escena)
    esc["salidas"] = (
        ejecutar(["git", "log", "--oneline", "--decorate=short", "-8"]),
        "\n".join(ejecutar(["git", "diff", "v1", "f7e6e95", "--", "auth.py"]).split("\n")[4:]),
        ejecutar([os.path.join(RAIZ, ".venv", "bin", "pytest"), "-q", "--no-header", "-o", "addopts=-p no:cacheprovider"]))
    with sync_playwright() as p:
        nav = p.chromium.launch(channel="chrome", headless=True)
        ctx = nav.new_context(viewport={"width": 1280, "height": 720}, locale="es-EC",
                              record_video_dir=tmp, record_video_size={"width": 1280, "height": 720})
        ctx.add_init_script(DECORADO)
        page = ctx.new_page()
        marcas = grabar(page, ctx, esc)
        webm = page.video.path()
        ctx.close(); nav.close()
    salida = os.path.join(AQUI, "portal_demo_sin_voz.mp4" if ESCALA == 1 else "ensayo.mp4")
    # -t corta en la marca FIN: el webm sigue grabando mientras se cierra el contexto
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", webm, "-t", f"{marcas[-1][0]:.2f}", "-c:v", "libx264", "-preset", "slow", "-crf", "20",
                    "-pix_fmt", "yuv420p", "-r", "30", "-movflags", "+faststart", salida], check=True)
    with open(os.path.join(AQUI, "tiempos.txt"), "w", encoding="utf-8") as f:
        for t, nombre in marcas:
            f.write(f"{int(t // 60)}:{int(t % 60):02d}  {nombre}\n")
    shutil.rmtree(tmp, ignore_errors=True)
    print("listo:", salida)


if __name__ == "__main__":
    main()
