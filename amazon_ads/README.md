# Analizador del Search Term Report de Amazon Ads

Lee el informe de términos de búsqueda de Sponsored Products tal cual lo descargas (`.xlsx` o `.csv`, en español o en inglés) y te propone qué hacer.

```bash
python analizar_search_terms.py ejemplo_search_terms.csv --acos-objetivo 30
python analizar_search_terms.py mi_informe.xlsx --acos-objetivo 25 --min-clics 15 --paso-max 10 --salida resultados/
```

## Qué propone

**Por término de búsqueda**

| Acción | Cuándo |
|---|---|
| NEGATIVIZAR | Al menos `--min-clics` clics y ningún pedido. Si es un ASIN, como negativo de producto |
| REVISAR SEGMENTACIÓN | Es tu propia palabra clave en exacta y no vende: baja la puja o páusala, no la negativices |
| COSECHAR | Al menos `--min-pedidos-cosecha` pedidos con ACoS por debajo del objetivo y todavía no está en exacta |
| YA EN EXACTA | Rinde bien, pero ya pujas por él en exacta en otra campaña: compara antes de decidir |
| VIGILAR | Vende, pero con ACoS por encima del objetivo |

**Por segmentación**: subir o bajar la puja en proporción al desvío del ACoS respecto al objetivo, **con un máximo de ±10 % por revisión** (configurable con `--paso-max`). Los cambios bruscos de puja desestabilizan las campañas; es mejor ajustar poco y a menudo. Si una segmentación tiene menos clics de los necesarios, te dice que esperes.

Con `--salida` guarda dos CSV (`propuestas_terminos.csv` y `propuestas_pujas.csv`) que se abren directamente en Excel o Google Sheets.

## Si no reconoce una columna

Detecta automáticamente las cabeceras habituales en español e inglés. Si tu informe usa otro nombre, indícalo:

```bash
python analizar_search_terms.py informe.csv --acos-objetivo 30 --mapa gasto="Inversión (EUR)" --mapa pedidos="Pedidos"
```

Campos: `termino`, `campana`, `grupo`, `segmentacion`, `concordancia`, `impresiones`, `clics`, `gasto`, `ventas`, `pedidos`.

## Antes de aplicar nada

- Son **propuestas**: revísalas. La herramienta no se conecta a tu cuenta ni cambia nada.
- Usa un periodo con datos suficientes (dos semanas como mínimo) y deja fuera los últimos días, cuyas ventas aún pueden atribuirse.
- Mira también tu posición orgánica en cada palabra clave antes de bajar o pausar: una palabra en la que ya estás arriba en orgánico necesita menos publicidad que una en la que no apareces.
