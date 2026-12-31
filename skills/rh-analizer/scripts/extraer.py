"""Extrae texto y señales de lectura de CV y perfiles (PDF, DOCX, ZIP de LinkedIn, TXT, MD)."""
import argparse
import csv
import io
import re
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree

# Del ZIP de LinkedIn solo se lee el perfil: ni mensajes, ni contactos, ni datos de terceros.
CSV_PERFIL = {"profile.csv", "profile summary.csv", "positions.csv", "education.csv", "skills.csv",
              "projects.csv", "certifications.csv", "languages.csv", "courses.csv", "honors.csv",
              "publications.csv", "volunteering.csv", "organizations.csv"}
OCULTAR = {"address", "birth date", "zip code"}
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def hay_columnas(palabras, ancho):
    """Busca una franja vertical que casi ninguna palabra cruza, con texto abundante a ambos lados."""
    if len(palabras) < 60:
        return False
    for pct in range(20, 81):
        x = ancho * pct / 100
        cruzan = sum(p[0] < x < p[2] for p in palabras)
        izq = sum(p[2] <= x for p in palabras)
        der = sum(p[0] >= x for p in palabras)
        if cruzan <= len(palabras) * 0.01 and min(izq, der) >= len(palabras) * 0.15:
            return True
    return False


def leer_pdf(ruta, salida):
    import pymupdf
    avisos, partes = [], []
    with pymupdf.open(ruta) as doc:
        for n, pagina in enumerate(doc, 1):
            texto = pagina.get_text()
            partes.append(texto)
            pagina.get_pixmap(dpi=110).save(salida / f"{ruta.stem}-p{n}.png")
            if hay_columnas(pagina.get_text("words"), pagina.rect.width):
                avisos.append(f"Página {n}: parece tener varias columnas. Revisa el orden de lectura en el texto.")
            if len(texto.strip()) < 100 and pagina.get_images():
                avisos.append(f"Página {n}: casi sin texto y con imágenes. Un lector automático no verá nada.")
        if len(doc) > 2:
            avisos.append(f"Tiene {len(doc)} páginas.")
    return "\n".join(partes), avisos


def leer_docx(ruta):
    with zipfile.ZipFile(ruta) as z:
        raiz = ElementTree.fromstring(z.read("word/document.xml"))
    avisos = []
    if raiz.find(f".//{W}tbl") is not None:
        avisos.append("Usa tablas: algunos lectores automáticos las desordenan.")
    if raiz.find(f".//{W}txbxContent") is not None:
        avisos.append("Usa cuadros de texto: algunos lectores automáticos los ignoran.")
    parrafos = ("".join(t.text or "" for t in p.iter(f"{W}t")) for p in raiz.iter(f"{W}p"))
    return "\n".join(parrafos), avisos


def leer_zip(ruta):
    partes = []
    with zipfile.ZipFile(ruta) as z:
        for nombre in sorted(z.namelist()):
            if Path(nombre).name.lower() not in CSV_PERFIL:
                continue
            filas = csv.DictReader(io.StringIO(z.read(nombre).decode("utf-8-sig")))
            partes.append(f"## {Path(nombre).stem}")
            for fila in filas:
                partes += [f"{k}: {v}" for k, v in fila.items()
                           if k and isinstance(v, str) and v.strip() and k.lower() not in OCULTAR]
                partes.append("")
    return "\n".join(partes), [] if partes else ["No contiene los CSV de perfil de LinkedIn."]


def senales(texto):
    avisos = []
    if re.search(r"[\ue000-\uf8ff\ufffd]", texto):
        avisos.append("Hay símbolos que no se leen como texto (iconos o fuentes raras).")
    if re.search(r"Ã[\x80-\xbf©³¡±]|â€", texto):
        avisos.append("Hay caracteres rotos por codificación.")
    return avisos


def procesar(ruta, salida):
    tipo = ruta.suffix.lower()
    if tipo == ".pdf":
        texto, avisos = leer_pdf(ruta, salida)
    elif tipo == ".docx":
        texto, avisos = leer_docx(ruta)
    elif tipo == ".zip":
        texto, avisos = leer_zip(ruta)
    elif tipo in {".txt", ".md"}:
        texto, avisos = ruta.read_text(encoding="utf-8"), []
    else:
        raise ValueError(f"Formato no admitido: {ruta.name}")
    destino = salida / f"{ruta.stem}{tipo.replace('.', '-')}.extraido.txt"
    destino.write_text(texto, encoding="utf-8")
    return destino, avisos + senales(texto)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("archivos", nargs="+", type=Path)
    ap.add_argument("--salida", type=Path, default=Path("datos"))
    args = ap.parse_args()
    args.salida.mkdir(parents=True, exist_ok=True)
    for ruta in args.archivos:
        destino, avisos = procesar(ruta, args.salida)
        print(f"{ruta.name} -> {destino}")
        for a in avisos:
            print(f"  aviso: {a}")


if __name__ == "__main__":
    main()
