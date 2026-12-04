"""Convierte informe.html en PDF con Chrome. Uso: python informe/generar_pdf.py"""
import os

from playwright.sync_api import sync_playwright

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
with open(os.path.join(RAIZ, "evidencias", "revision2_pytest.txt"), encoding="utf-8") as f:
    lineas = [l.rstrip().replace("tests/test_seguridad.py::", "") for l in f if "PASSED" in l or "FAILED" in l or " passed" in l]
html = open(os.path.join(AQUI, "informe.html"), encoding="utf-8").read().replace("__PYTEST__", "\n".join(lineas))
tmp = os.path.join(AQUI, "_informe_render.html")
open(tmp, "w", encoding="utf-8").write(html)
PIE = '<div style="font-size:9px;width:100%;text-align:center;font-family:Arial"><span class="pageNumber"></span></div>'
with sync_playwright() as p:
    nav = p.chromium.launch(channel="chrome", headless=True)
    page = nav.new_page()
    page.goto("file://" + tmp)
    page.pdf(path=os.path.join(AQUI, "Informe_Revision_de_Codigo_Portal_Academico.pdf"), format="A4",
             display_header_footer=True, header_template="<span></span>", footer_template=PIE,
             print_background=True, prefer_css_page_size=True)
    nav.close()
os.remove(tmp)
