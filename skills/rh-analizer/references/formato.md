# Formato de los JSON

UTF-8. Las listas que no apliquen se omiten y su sección desaparece del PDF.

## fuentes.json

```json
{"fuentes": [
  {"id": "li-turno-1", "origen": "LinkedIn", "seccion": "Experiencia · Acme", "texto": "Texto literal"}
]}
```

## informe.json

```json
{
  "idioma": "es",
  "persona": "Nombre", "fecha": "2027-01-15", "objetivo": "Puesto y mercado",
  "base": "Qué se ha analizado y qué no",
  "veredicto": "Dos o tres frases francas",
  "fortalezas": ["Lo que ya funciona y no hay que tocar"],
  "areas": [{"nombre": "Titular", "estado": "urgente|mejorable|fuerte", "nota": "Por qué"}],
  "prioridades": [{"titulo": "", "motivo": "", "accion": "", "tiempo": "10 min"}],
  "contradicciones": [{"tema": "", "versiones": ["LinkedIn: ...", "CV: ..."], "solucion": ""}],
  "cargos": [{"empresa": "", "actual": "", "propuesto": "", "motivo": ""}],
  "textos": [{
    "id": "titular-es", "grupo": "Titular", "titulo": "Titular en español",
    "campo": "titular|acerca|cargo|puesto|proyecto|cv|libre",
    "antes": "", "despues": "Texto para pegar", "motivo": "",
    "alternativas": [{"uso": "Cuándo usarla", "texto": ""}]
  }],
  "aptitudes": {
    "primeras": ["Python"],
    "anadir": [{"nombre": "", "fuente": "id de la fuente que lo prueba"}],
    "corregir": [{"de": "", "a": ""}],
    "quitar": [{"nombre": "", "motivo": ""}]
  },
  "visual": [{"elemento": "Foto", "bien": "", "cambiar": "", "como": ""}],
  "preguntas": [{"pregunta": "", "frase": "Cómo quedaría el texto con el dato"}],
  "plan": [{"cuando": "Hoy", "tareas": [""]}],
  "trazabilidad": [
    {"fuente": "li-turno-1", "accion": "conservado|fusionado|movido|retirado|sin_cambios", "destino": ["id de texto, o aptitudes"], "motivo": ""}
  ],
  "cifras_confirmadas": [{"valor": "300", "origen": "Dicho por la persona el 15/01"}]
}
```

- `grupo` agrupa los textos en el PDF. Usa el mismo para las versiones de un texto en varios idiomas y sigue el orden del perfil.
- `destino` es obligatorio salvo en `retirado`, que exige `motivo`, y en `sin_cambios`, para lo que se deja como está.
- `motivo` se explica en una o dos frases, para la persona y no para otro experto.

## Qué comprueba verificar.py

**Errores**: fuente sin destino, destino inexistente, retirada sin motivo, cifra que no está en las fuentes, límite de caracteres superado, hueco sin rellenar, caracteres rotos y aptitud añadida sin prueba.

**Avisos**: término técnico que se pierde entre la fuente y su destino, y fórmulas vacías.

No comprueba que una frase sea cierta ni que esté bien escrita. Eso es cosa tuya.
