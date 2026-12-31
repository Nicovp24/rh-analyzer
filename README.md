# RH Analizer

[![Licencia: MIT](https://img.shields.io/badge/licencia-MIT-0c5c4c)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-0c5c4c)](requirements.txt)
[![Formato: Agent Skill](https://img.shields.io/badge/formato-Agent%20Skill-0c5c4c)](skills/rh-analizer/SKILL.md)

**Revisa tu CV y tu LinkedIn, y te devuelve los textos ya escritos en un PDF. La IA redacta; el código comprueba que no se haya inventado cifras ni haya perdido datos por el camino.**

*An agent skill that audits a CV and LinkedIn profile and returns a PDF with ready-to-paste text. The AI writes; deterministic code checks for invented figures and lost information. Instructions are in Spanish; reports can be in Spanish or English.*

![Textos del informe de ejemplo, con el antes, el después y el motivo de cada cambio](docs/img/textos.png)

[Por qué](#por-qué) · [Qué obtienes](#qué-obtienes) · [Empezar](#empezar) · [Cómo funciona](#cómo-funciona) · [Decisiones](#decisiones-de-diseño) · [Privacidad](#privacidad) · [Limitaciones](#limitaciones)

## Por qué

Pídele a un modelo de lenguaje que mejore un CV y suele pasar una de estas dos cosas: añade un «aumenté la eficiencia un 30 %» que nadie ha medido, o resume tanto que desaparece algo importante. Y no avisa de ninguna de las dos.

RH Analizer trata el CV como un conjunto de datos con origen. Cada dato entra en un inventario, y el informe no se da por bueno hasta que todos tienen un destino.

## Qué obtienes

- **Textos listos para pegar**: titular, «Acerca de», cargos, experiencia, proyectos, formación y perfil del CV, en cada idioma que uses.
- **Contradicciones** entre CV, LinkedIn, web y GitHub, antes de que las encuentre un reclutador.
- **Prioridades y plan**, con el motivo de cada cambio.
- **Foto, banner y aptitudes**: qué funciona, qué cambiar y cómo.
- **Preguntas** sobre las cifras que faltan y la frase en la que irían.
- **Tabla de trazabilidad**: dónde ha acabado cada dato original o por qué se retira.

![Tabla que muestra el destino de cada dato original](docs/img/trazabilidad.png)

Las capturas son del [ejemplo incluido](ejemplos/lucia), con una persona inventada.

## Empezar

Necesitas Python 3.10 o posterior, Chrome, Edge o Chromium, y un asistente compatible con skills.

```bash
pip install -r requirements.txt
```

Copia la carpeta `skills/rh-analizer` en la carpeta de skills de tu asistente. Su documentación indica dónde está.

Reúne lo que tengas:

| Material | Cómo conseguirlo |
|---|---|
| CV | PDF, DOCX o texto |
| Perfil de LinkedIn | En tu perfil, **Recursos → Guardar en PDF**, o la copia de tus datos en ZIP |
| Foto y banner | Una captura de la cabecera del perfil |
| De 3 a 5 ofertas | Pega el texto. Opcional, pero es lo que más mejora el resultado |

Y pídelo con tus palabras:

> Revisa mi CV y mi LinkedIn. Busco trabajo de analista de datos en Madrid.

### Probarlo sin asistente

El ejemplo ya trae el análisis hecho, así que puedes verificarlo y generar su PDF:

```bash
python skills/rh-analizer/scripts/verificar.py ejemplos/lucia/fuentes.json ejemplos/lucia/informe.json
python skills/rh-analizer/scripts/generar.py ejemplos/lucia/informe.json
```

## Cómo funciona

```mermaid
flowchart LR
  A[CV y LinkedIn] --> B[extraer.py]
  B --> C[IA: inventario]
  C --> F[(fuentes.json)]
  F --> D[IA: diagnóstico y redacción]
  D --> I[(informe.json)]
  F --> V{verificar.py}
  I --> V
  V -->|errores| D
  V -->|correcto| G[generar.py]
  G --> P[PDF y textos.md]
```

| Pieza | Quién la hace | Qué hace |
|---|---|---|
| `extraer.py` | Código | Saca el texto, convierte cada página del PDF en imagen y avisa de columnas, tablas o caracteres rotos |
| Inventario | IA | Divide el material en datos sueltos, cada uno con su identificador |
| Diagnóstico y redacción | IA | Aplica las guías de [`references/`](skills/rh-analizer/references) y escribe los textos |
| `verificar.py` | Código | Devuelve error si algo no cuadra |
| `generar.py` | Código | Crea el PDF y un archivo con los textos para copiar |

Si al ejemplo se le añade una cifra falsa y se le quita el destino de un dato, el verificador responde:

```text
ERROR  [exp-es] la cifra 12000 no está en las fuentes.
ERROR  La fuente li-exp-2 no tiene destino: se perdería sin avisar.

4 fuentes, 2 errores, 0 avisos
```

También comprueba límites de caracteres, huecos sin rellenar, caracteres rotos, aptitudes sin prueba y términos técnicos que no llegan al texto final.

## Decisiones de diseño

- **La IA redacta y el código verifica.** Pedirle a un modelo que no invente es una instrucción. Comparar cada cifra con las fuentes es una comprobación.
- **Una skill, no una extensión.** LinkedIn [prohíbe las extensiones y bots](https://www.linkedin.com/help/linkedin/answer/a1341387) que copian datos o automatizan acciones, y puede restringir la cuenta. Se trabaja con archivos que exporta la propia persona.
- **JSON entre el análisis y el PDF.** El contenido se puede verificar, corregir y volver a maquetar sin repetir el análisis.
- **El navegador como motor de PDF.** HTML y CSS dan control sobre la maquetación, y casi todo el mundo tiene ya uno instalado.
- **Sin puntuación ATS.** Cada sistema lee los CV a su manera. Una nota universal sería inventada, justo lo que se quiere evitar.

## Privacidad

- El material y los informes se guardan en `datos/` e `informes/`, que Git ignora.
- Los scripts no envían nada a internet. Tu asistente de IA sí recibe el contenido: revisa sus condiciones.
- Del ZIP de LinkedIn solo se leen los archivos del perfil. Mensajes y contactos se ignoran, y la dirección, el código postal y la fecha de nacimiento se descartan.

## Limitaciones

- El verificador no sabe si una frase es cierta. Una cifra real usada en el contexto equivocado, o escrita con letras, no se detecta. Lee los textos antes de publicarlos.
- La calidad del diagnóstico y de la redacción depende del modelo.
- La detección de columnas es aproximada y no simula ningún ATS concreto.
- Solo se ha probado en Windows y con un asistente. Otros que lean `SKILL.md` y otros sistemas deberían funcionar.

## Desarrollo

```text
skills/rh-analizer/
├── SKILL.md        Flujo de trabajo para el asistente
├── references/     Criterios de redacción, LinkedIn, CV y formato de datos
├── scripts/        Extraer, verificar y generar
└── assets/         Plantilla del PDF y etiquetas en español e inglés
ejemplos/lucia/     Caso completo con datos inventados
tests/              Tests de los scripts
```

```bash
pip install pytest
pytest
```

Para proponer una comprobación nueva, añade un test con el caso que debería detectar. No incluyas CV reales en issues ni en pull requests.

## Licencia

[MIT](LICENSE). PyMuPDF se instala aparte y tiene licencia AGPL o comercial: tenlo en cuenta si integras la skill en un producto cerrado.
