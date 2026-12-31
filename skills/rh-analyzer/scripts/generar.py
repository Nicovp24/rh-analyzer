"""Convierte informe.json en un PDF para leer y un textos.md para copiar."""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
from pathlib import Path

from jinja2 import Environment, FileSystemLoader

ASSETS = Path(__file__).resolve().parent.parent / "assets"
LIMITES = {"titular": 220, "acerca": 2600, "cargo": 100, "puesto": 2000, "proyecto": 2000}
ETIQUETAS = json.loads((ASSETS / "etiquetas.json").read_text(encoding="utf-8"))


def buscar_navegador():
    if ruta := os.environ.get("CHROME_PATH"):
        return ruta
    for nombre in ("google-chrome", "chromium", "chromium-browser", "chrome", "msedge", "microsoft-edge"):
        if ruta := shutil.which(nombre):
            return ruta
    candidatos = [Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")]
    for var in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"):
        if base := os.environ.get(var):
            candidatos += [Path(base, "Google/Chrome/Application/chrome.exe"),
                           Path(base, "Microsoft/Edge/Application/msedge.exe")]
    for c in candidatos:
        if c.exists():
            return str(c)
    sys.exit("No encuentro Chrome, Edge ni Chromium. Indica la ruta en CHROME_PATH.")


def agrupar(textos):
    grupos = {}
    for t in textos:
        grupos.setdefault(t["grupo"], []).append(t)
    return grupos


def vista_traza(informe, fuentes):
    """Une cada dato original con la sección en la que ha acabado."""
    e = ETIQUETAS.get(informe.get("idioma", "es"), ETIQUETAS["es"])
    secciones = {t["id"]: t["grupo"] for t in informe.get("textos", [])} | {"aptitudes": e["aptitudes"]}
    origen = {f["id"]: f for f in fuentes["fuentes"]}
    filas = []
    for r in informe.get("trazabilidad", []):
        f = origen[r["fuente"]]
        destinos = ", ".join(dict.fromkeys(secciones.get(d, d) for d in r.get("destino", [])))
        partes = [e.get(r["accion"], destinos), r.get("motivo", "")]
        filas.append({"texto": f["texto"], "lugar": f"{f['origen']} · {f['seccion']}",
                      "destino": ". ".join(p.rstrip(".") for p in partes if p)})
    return filas


def crear_html(informe):
    env = Environment(loader=FileSystemLoader(ASSETS), autoescape=True, trim_blocks=True, lstrip_blocks=True)
    idioma = informe.get("idioma", "es")
    return env.get_template("informe.html.j2").render(
        i=informe, e=ETIQUETAS.get(idioma, ETIQUETAS["es"]), idioma=idioma,
        grupos=agrupar(informe.get("textos", [])), limites=LIMITES)


def crear_md(informe):
    e = ETIQUETAS.get(informe.get("idioma", "es"), ETIQUETAS["es"])
    lineas = [f"# {e['textos']} · {informe['persona']}", ""]
    for grupo, textos in agrupar(informe.get("textos", [])).items():
        lineas += [f"## {grupo}", ""]
        for t in textos:
            lineas += [f"### {t['titulo']}", "", "```text", t["despues"], "```", ""]
            for a in t.get("alternativas", []):
                lineas += [f"{a['uso']}:", "", "```text", a["texto"], "```", ""]
    return "\n".join(lineas)


def a_pdf(html, destino):
    destino.unlink(missing_ok=True)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        pagina = Path(tmp, "informe.html")
        pagina.write_text(html, encoding="utf-8")
        r = subprocess.run([buscar_navegador(), "--headless=new", "--disable-gpu", "--no-first-run",
                            f"--user-data-dir={Path(tmp, 'perfil')}", "--no-pdf-header-footer",
                            f"--print-to-pdf={destino.resolve()}", pagina.as_uri()],
                           capture_output=True, timeout=120)
    if not destino.exists():
        sys.exit("El navegador no generó el PDF:\n" + r.stderr.decode(errors="replace")[-1500:])


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("informe", type=Path)
    ap.add_argument("--fuentes", type=Path, help="por defecto, fuentes.json junto al informe")
    ap.add_argument("--salida", type=Path, default=Path("informes"))
    args = ap.parse_args()
    informe = json.loads(args.informe.read_text(encoding="utf-8"))
    ruta_fuentes = args.fuentes or args.informe.with_name("fuentes.json")
    if ruta_fuentes.exists():
        informe["traza_vista"] = vista_traza(informe, json.loads(ruta_fuentes.read_text(encoding="utf-8")))
    args.salida.mkdir(parents=True, exist_ok=True)
    plano = unicodedata.normalize("NFKD", informe["persona"]).encode("ascii", "ignore").decode().lower()
    base = f"informe-{re.sub(r'[^a-z0-9]+', '-', plano).strip('-')}-{informe['fecha']}"
    pdf, md = args.salida / f"{base}.pdf", args.salida / f"{base}-textos.md"
    a_pdf(crear_html(informe), pdf)
    md.write_text(crear_md(informe), encoding="utf-8")
    print(pdf.resolve(), md.resolve(), sep="\n")


if __name__ == "__main__":
    main()
