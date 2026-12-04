"""Genera memoria/memoria.pdf a partir de memoria/memoria.md.

Markdown -> HTML (python-markdown), fórmulas con KaTeX y PDF con Chrome en modo
sin ventana (--headless --print-to-pdf). Necesita Google Chrome instalado y
conexión a internet (KaTeX se carga desde cdn.jsdelivr.net).

Uso: python scripts/14_memoria_pdf.py
"""

import html
import re
import subprocess
import sys
from pathlib import Path

import markdown

RAIZ = Path(__file__).resolve().parents[1]
MD = RAIZ / "memoria" / "memoria.md"
HTML = RAIZ / "memoria" / "_memoria_para_pdf.html"  # temporal: junto al .md para que ../figures/ funcione
PDF = RAIZ / "memoria" / "memoria.pdf"
CHROMES = [
    Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
    Path(r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"),
    Path("/usr/bin/google-chrome"),
    Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"),
]
KATEX = "https://cdn.jsdelivr.net/npm/katex@0.16.11/dist"

ESTILO = """
@page { size: A4; margin: 2.2cm 2cm; }
body { font-family: "Segoe UI", "DejaVu Sans", Arial, sans-serif; font-size: 10.5pt; line-height: 1.45; color: #111; }
h1 { font-size: 20pt; margin-bottom: 0.2em; }
h2 { font-size: 15pt; margin-top: 1.6em; border-bottom: 1px solid #999; padding-bottom: 2px; page-break-after: avoid; }
h3 { font-size: 12.5pt; margin-top: 1.3em; page-break-after: avoid; }
h4 { font-size: 11pt; margin-top: 1.1em; page-break-after: avoid; }
p, li { text-align: justify; }
table { border-collapse: collapse; margin: 0.8em 0; font-size: 9pt; page-break-inside: avoid; }
th, td { border: 1px solid #aaa; padding: 3px 6px; vertical-align: top; }
th { background: #eee; }
img { max-width: 100%; display: block; margin: 0.8em auto; page-break-inside: avoid; }
pre { background: #f4f4f4; padding: 8px; font-size: 8.5pt; white-space: pre-wrap; page-break-inside: avoid; }
code { font-family: Consolas, "DejaVu Sans Mono", monospace; font-size: 9pt; }
blockquote { border-left: 3px solid #999; margin-left: 0; padding-left: 12px; color: #333; }
.katex-display { margin: 0.6em 0; }
"""


def proteger_formulas(texto):
    """Saca las fórmulas ($$...$$ y $...$) antes de convertir el Markdown, para
    que no se interpreten guiones bajos o asteriscos como formato."""
    formulas = []

    def guardar(m):
        formulas.append(m.group(0))
        return f"FORMULAKATEX{len(formulas) - 1}FIN"

    texto = re.sub(r"\$\$.+?\$\$", guardar, texto, flags=re.S)
    texto = re.sub(r"(?<![\\$])\$(?!\s)[^$\n]+?(?<!\s)\$", guardar, texto)
    return texto, formulas


def main():
    texto, formulas = proteger_formulas(MD.read_text(encoding="utf-8"))
    cuerpo = markdown.markdown(texto, extensions=["tables", "fenced_code", "sane_lists"])
    cuerpo = re.sub(r"FORMULAKATEX(\d+)FIN", lambda m: html.escape(formulas[int(m.group(1))]), cuerpo)

    titulo = MD.read_text(encoding="utf-8").splitlines()[0].lstrip("# ").strip()
    HTML.write_text(f"""<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8"><title>{html.escape(titulo)}</title>
<link rel="stylesheet" href="{KATEX}/katex.min.css">
<script src="{KATEX}/katex.min.js"></script>
<script src="{KATEX}/contrib/auto-render.min.js"></script>
<style>{ESTILO}</style></head>
<body>{cuerpo}
<script>renderMathInElement(document.body, {{delimiters: [
  {{left: "$$", right: "$$", display: true}}, {{left: "$", right: "$", display: false}}],
  throwOnError: false}});</script>
</body></html>""", encoding="utf-8")

    chrome = next((c for c in CHROMES if c.exists()), None)
    if chrome is None:
        sys.exit("No se encuentra Google Chrome; abre el HTML en un navegador y guárdalo como PDF.")
    subprocess.run([str(chrome), "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                    "--virtual-time-budget=20000", f"--print-to-pdf={PDF}", HTML.as_uri()],
                   check=True, capture_output=True)
    HTML.unlink()
    print(f"Guardado en {PDF} ({PDF.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
