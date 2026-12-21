# Herramientas de listing para Amazon

## Revisor de listing — `revisar_listing.py`

Revisa tu listing antes de subirlo y te avisa de lo que Amazon puede rechazar o de lo que estás desaprovechando.

```bash
python revisar_listing.py ejemplo_listing.json
python revisar_listing.py mi_listing.json --titulo-max 150 --vineta-max 500 --backend-max-bytes 249
```

Formato del JSON:

```json
{
  "marca": "MiMarca",
  "titulo": "...",
  "vinetas": ["...", "...", "...", "...", "..."],
  "descripcion": "...",
  "backend": "palabras separadas por espacios"
}
```

Qué comprueba:

| Nivel | Comprobación |
|---|---|
| ✖ ERROR | Título, viñetas o descripción por encima del límite; backend por encima del límite **en bytes**; caracteres no permitidos en el título (`! $ ? _ { } ^ ¬ ¦`); palabras repetidas más de dos veces en el título; texto promocional ("envío gratis", "el mejor", "oferta"…) |
| ⚠ AVISO | Marca ausente del título; exceso de mayúsculas; menos de 5 viñetas; posibles afirmaciones de salud ("cura", "quema grasa", "antibacteriano"…); comas en el backend; palabras del backend que ya están en el texto visible; marca en el backend |
| ℹ INFO | Campos con mucho espacio sin aprovechar; palabras vacías en el backend |

Devuelve código de salida 1 si hay errores, así que puedes usarlo en un proceso automático.

## Palabras clave de backend — `backend_keywords.py`

Le das una lista de palabras clave candidatas (por orden de prioridad) y te devuelve el campo de backend listo para pegar:

```bash
python backend_keywords.py ejemplo_candidatas.txt --listing ejemplo_listing.json
```

1. Separa las frases en palabras sueltas (Amazon las combina en cualquier orden).
2. Quita lo que ya está en el título y las viñetas, los duplicados, las palabras vacías y tu marca.
3. Rellena hasta el límite de bytes por orden de prioridad y te dice qué no ha cabido.

Truco: en amazon.es la gente también busca en catalán, gallego, euskera y portugués. Añade esos términos a las candidatas: no caben en el texto visible pero sí en el backend.

> Los límites cambian según la categoría y Amazon los actualiza. Comprueba la guía de estilo vigente de tu categoría.
