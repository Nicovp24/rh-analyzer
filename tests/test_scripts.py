import copy
import json
import sys
import zipfile
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "skills/rh-analizer/scripts"))
import extraer  # noqa: E402
import generar  # noqa: E402
import verificar  # noqa: E402

EJEMPLO = RAIZ / "ejemplos/lucia"


@pytest.fixture
def datos():
    return [json.loads((EJEMPLO / f"{n}.json").read_text(encoding="utf-8")) for n in ("fuentes", "informe")]


def errores(fuentes, informe):
    return "\n".join(verificar.verificar(fuentes, informe)[0])


def test_el_ejemplo_es_valido(datos):
    assert errores(*datos) == ""


@pytest.mark.parametrize("texto, esperado", [
    ("1.000 y 1,000 y 1000", {"1000"}), ("Edición #079", {"79"}), ("2,5 y 2.5", {"2.5"}), ("GPT4 y v2", set()),
])
def test_numeros(texto, esperado):
    assert verificar.numeros(texto) == esperado


def test_bloquea_cifra_inventada_y_acepta_confirmada(datos):
    fuentes, informe = datos
    informe["textos"][0]["despues"] += " 87 %"
    assert "la cifra 87" in errores(fuentes, informe)
    informe["cifras_confirmadas"] = [{"valor": "87", "origen": "la persona"}]
    assert errores(fuentes, informe) == ""


def test_revisa_tambien_las_alternativas(datos):
    fuentes, informe = datos
    informe["textos"][0]["alternativas"] = [{"uso": "x", "texto": "Equipo de 99 personas"}]
    assert "la cifra 99" in errores(fuentes, informe)


@pytest.mark.parametrize("cambio, mensaje", [
    (lambda i: i["trazabilidad"].pop(), "se perdería sin avisar"),
    (lambda i: i["trazabilidad"][0].update(accion="retirado", motivo=" "), "retirado sin motivo"),
    (lambda i: i["trazabilidad"][0].update(destino=["nada"]), "no existe"),
    (lambda i: i["trazabilidad"][0].update(destino=[]), "falta el destino"),
    (lambda i: i["textos"][0].update(despues="a" * 221), "el límite es 220"),
    (lambda i: i["textos"][0].update(despues="Ahorré [X horas]"), "hueco sin rellenar"),
    (lambda i: i["textos"][0].update(despues="cÃ³digo"), "caracteres rotos"),
    (lambda i: i["aptitudes"]["anadir"].append({"nombre": "Rust"}), "sin una fuente"),
])
def test_detecta_errores(datos, cambio, mensaje):
    fuentes, informe = copy.deepcopy(datos)
    cambio(informe)
    assert mensaje in errores(fuentes, informe)


def test_avisa_de_termino_perdido(datos):
    fuentes, informe = datos
    traza = informe["trazabilidad"][0]
    traza["motivo"] = ""
    next(f for f in fuentes["fuentes"] if f["id"] == traza["fuente"])["texto"] += " Con PostgreSQL."
    assert any("PostgreSQL" in a for a in verificar.verificar(fuentes, informe)[1])


def test_zip_ignora_mensajes_y_direccion(tmp_path):
    ruta = tmp_path / "copia.zip"
    with zipfile.ZipFile(ruta, "w") as z:
        z.writestr("Profile.csv", "Headline,Address\nAnalista,Calle Falsa\n")
        z.writestr("messages.csv", "Content\nsecreto\n")
        z.writestr("Connections.csv", "Name\nOtra persona\n")
    texto, _ = extraer.leer_zip(ruta)
    assert "Analista" in texto
    assert not any(x in texto for x in ("Calle", "secreto", "Otra persona"))


def test_detecta_columnas():
    fila = lambda x, y: (x, y, x + 40, y + 8)  # noqa: E731
    dos = [fila(x, y * 10) for y in range(20) for x in (20, 70, 250, 300, 350)]
    una = [fila(x + y % 7 * 5, y * 10) for y in range(20) for x in range(20, 440, 42)]
    assert extraer.hay_columnas(dos, 420)
    assert not extraer.hay_columnas(una, 480)


def test_html_escapa_y_muestra_la_trazabilidad(datos):
    fuentes, informe = datos
    informe["veredicto"] = "<script>alert(1)</script>"
    informe["traza_vista"] = generar.vista_traza(informe, fuentes)
    html = generar.crear_html(informe)
    assert "<script>" not in html
    assert fuentes["fuentes"][0]["texto"] in html
