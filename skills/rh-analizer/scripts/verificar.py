"""Comprueba que el informe no inventa cifras, no pierde datos y respeta los límites."""
import argparse
import json
import re
import sys
from pathlib import Path

LIMITES = {"titular": 220, "acerca": 2600, "cargo": 100, "puesto": 2000, "proyecto": 2000}
ACCIONES = {"conservado", "fusionado", "movido", "retirado", "sin_cambios"}
VACIAS = ["responsable de", "encargado de", "participación activa", "apasionad", "proactiv", "dinámic",
          "responsible for", "passionate", "results-driven", "hard-working", "team player"]
HUECO = re.compile(r"\[[^\]]*\]|\bXX+\b|\bTODO\b|\bX ?%")
ROTO = re.compile(r"Ã[\x80-\xbf©³¡±]|â€|\ufffd")
NUMERO = re.compile(r"(?<![A-Za-z0-9])\d+(?:[.,]\d+)*")
# Palabras con mayúscula interna, siglas, o con punto o dígito dentro: FastAPI, JWT, Node.js, GH-200.
TERMINO = re.compile(r"\b(?:[A-Z][a-z]+[A-Z]\w*|[A-Z]{2,}\w*|[A-Z][a-z]+\.js)\b")


def numeros(texto):
    """Normaliza miles y ceros iniciales: 1.000, 1,000 y 1000 son la misma cifra, y 079 es 79."""
    limpios = (re.sub(r"[.,](?=\d{3}(?:\D|$))", "", n).replace(",", ".") for n in NUMERO.findall(texto))
    return {re.sub(r"^0+(?=\d)", "", n) for n in limpios}


def verificar(fuentes, informe):
    errores, avisos = [], []
    origen = {f["id"]: f["texto"] for f in fuentes["fuentes"]}
    if len(origen) != len(fuentes["fuentes"]):
        errores.append("Hay ids de fuente repetidos.")
    textos = {t["id"]: t for t in informe.get("textos", [])}
    if len(textos) != len(informe.get("textos", [])):
        errores.append("Hay ids de texto repetidos.")

    permitidos = set().union(*(numeros(t) for t in origen.values()), set())
    permitidos |= {n for c in informe.get("cifras_confirmadas", []) for n in numeros(str(c["valor"]))}

    for t in textos.values():
        for cuerpo in [t["despues"], *(a["texto"] for a in t.get("alternativas", []))]:
            donde = f"[{t['id']}]"
            limite = LIMITES.get(t.get("campo"))
            if limite and len(cuerpo) > limite:
                errores.append(f"{donde} {len(cuerpo)} caracteres; el límite es {limite}.")
            for n in sorted(numeros(cuerpo) - permitidos):
                errores.append(f"{donde} la cifra {n} no está en las fuentes.")
            if m := HUECO.search(cuerpo):
                errores.append(f"{donde} hueco sin rellenar: {m.group()}")
            if ROTO.search(cuerpo):
                errores.append(f"{donde} caracteres rotos.")
            avisos += [f"{donde} fórmula vacía: «{v}»" for v in VACIAS if v in cuerpo.lower()]

    apt = informe.get("aptitudes", {})
    for a in apt.get("anadir", []):
        if a.get("fuente") not in origen:
            errores.append(f"Aptitud «{a['nombre']}» sin una fuente que la pruebe.")
        elif a["nombre"].lower() not in origen[a["fuente"]].lower():
            avisos.append(f"Aptitud «{a['nombre']}»: su nombre no aparece tal cual en {a['fuente']}.")
    texto_apt = " ".join(apt.get("primeras", []) + [a["nombre"] for a in apt.get("anadir", [])]
                         + [c["a"] for c in apt.get("corregir", [])])

    cubiertas = set()
    for r in informe.get("trazabilidad", []):
        fid, accion = r["fuente"], r["accion"]
        if fid not in origen:
            errores.append(f"Trazabilidad: la fuente {fid} no existe.")
            continue
        cubiertas.add(fid)
        if accion not in ACCIONES:
            errores.append(f"Trazabilidad {fid}: acción desconocida «{accion}».")
        elif accion == "retirado":
            if not r.get("motivo", "").strip():
                errores.append(f"Trazabilidad {fid}: retirado sin motivo.")
        elif accion != "sin_cambios":
            destinos = r.get("destino", [])
            if not destinos:
                errores.append(f"Trazabilidad {fid}: falta el destino.")
            malos = [d for d in destinos if d != "aptitudes" and d not in textos]
            errores += [f"Trazabilidad {fid}: el destino {d} no existe." for d in malos]
            final = " ".join(textos[d]["despues"] for d in destinos if d in textos) + " " + texto_apt
            perdidos = sorted({p for p in TERMINO.findall(origen[fid]) if p.lower() not in final.lower()})
            if perdidos and not malos and not r.get("motivo"):
                avisos.append(f"Trazabilidad {fid}: no llega al destino: {', '.join(perdidos)}")
    errores += [f"La fuente {f} no tiene destino: se perdería sin avisar." for f in origen if f not in cubiertas]
    return errores, avisos


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("fuentes", type=Path)
    ap.add_argument("informe", type=Path)
    args = ap.parse_args()
    datos = [json.loads(p.read_text(encoding="utf-8")) for p in (args.fuentes, args.informe)]
    errores, avisos = verificar(*datos)
    for e in errores:
        print("ERROR ", e)
    for a in avisos:
        print("aviso ", a)
    print(f"\n{len(datos[0]['fuentes'])} fuentes, {len(errores)} errores, {len(avisos)} avisos")
    return 1 if errores else 0


if __name__ == "__main__":
    sys.exit(main())
