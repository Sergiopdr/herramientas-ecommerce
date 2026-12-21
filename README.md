# 🧰 Herramientas e-commerce

Herramientas gratuitas y de código abierto para quien vende online, sobre todo en **Amazon**: rentabilidad FBA, revisión de listings, palabras clave de backend, análisis de publicidad, reposición de stock, análisis de reseñas y utilidades del día a día.

- **Sin instalar nada:** solo necesitas Python 3.10 o superior. Ninguna herramienta usa librerías externas.
- **Sin conectarse a tu cuenta:** trabajan con los informes que tú descargas. No envían datos a ningún sitio.
- **En español**, pensadas para amazon.es y el resto de marketplaces europeos (IVA incluido en el precio, comas decimales, informes en español o en inglés).

> 🌐 ¿No programas? Abre la [calculadora de rentabilidad web](web/calculadora-rentabilidad.html) en tu navegador: un solo archivo, sin instalar nada.

## Herramientas

| Carpeta | Herramienta | Para qué sirve |
|---|---|---|
| [`calculadoras`](calculadoras) | `rentabilidad_fba.py` | Beneficio, margen, ROI, **ACoS de equilibrio**, CPC máximo y precio necesario para un margen objetivo |
| [`amazon_listing`](amazon_listing) | `revisar_listing.py` | Revisa título, viñetas y backend antes de publicar: límites, caracteres prohibidos, repeticiones, texto promocional, afirmaciones de salud |
| [`amazon_listing`](amazon_listing) | `backend_keywords.py` | Monta las palabras clave de backend hasta el límite de **bytes**, sin repetir lo que ya está en el texto visible |
| [`amazon_ads`](amazon_ads) | `analizar_search_terms.py` | Analiza el Search Term Report: qué **negativizar**, qué **cosechar** y cuánto subir o bajar cada puja (de forma progresiva) |
| [`inventario`](inventario) | `reposicion.py` | Días de cobertura, fecha de rotura de stock, fecha límite de pedido y unidades a pedir por SKU |
| [`resenas`](resenas) | `analizar_resenas.py` | De qué se quejan y qué valoran los clientes, a partir de un CSV de reseñas tuyas o de la competencia |
| [`utilidades`](utilidades) | `validar_ean.py` | Valida códigos EAN-13, UPC, EAN-8 y GTIN-14 y calcula el dígito de control |
| [`utilidades`](utilidades) | `generar_utm.py` | Crea enlaces con parámetros UTM normalizados para medir campañas |
| [`web`](web) | `calculadora-rentabilidad.html` | La calculadora de rentabilidad en una página web |

Cada carpeta tiene su propio README con ejemplos.

## Empezar en 1 minuto

```bash
git clone https://github.com/Sergiopdr/herramientas-ecommerce.git
cd herramientas-ecommerce

# ¿Cuánto gano con este producto?
python calculadoras/rentabilidad_fba.py --precio 24.99 --coste 5.20 --fba 3.45 --publicidad 1.50 --cvr 12

# ¿Qué falla en mi listing?
python amazon_listing/revisar_listing.py amazon_listing/ejemplo_listing.json

# ¿Qué hago con mi publicidad?
python amazon_ads/analizar_search_terms.py amazon_ads/ejemplo_search_terms.csv --acos-objetivo 30
```

Ejemplo de salida de la calculadora:

```
Precio de venta (con IVA)           24,99 €
  − IVA                              4,34 €
Precio sin IVA                      20,65 €
  − Comisión por referencia          3,75 €
  − Tarifa FBA                       3,45 €
  − Coste del producto               5,20 €
Beneficio antes de publicidad        8,25 €
  − Publicidad por unidad            1,50 €
BENEFICIO POR UNIDAD                 6,75 €
Margen (sobre precio sin IVA)       32,70 %
ROI (sobre coste de producto)      129,89 %
ACoS de equilibrio                  33,03 %
CPC máximo rentable                  0,99 €
```

Todas las herramientas aceptan `--help` para ver sus opciones.

## Tests

```bash
python -m unittest discover tests
```

## Avisos importantes

- **Las reglas y tarifas de Amazon cambian.** Los límites de caracteres, las comisiones y las tarifas FBA son configurables y vienen con valores orientativos. Comprueba siempre los vigentes en Seller Central y en la guía de estilo de tu categoría.
- **Son propuestas, no órdenes.** El analizador de publicidad sugiere acciones; revísalas antes de aplicarlas en tu cuenta.
- Nada de esto es asesoramiento fiscal ni legal.

## Contribuir

¿Echas en falta una herramienta o has encontrado un error? Abre un *issue* o un *pull request*. Lee [CONTRIBUTING.md](CONTRIBUTING.md) para empezar. Ideas bienvenidas:

- Calculadora de tarifas de almacenamiento FBA de larga duración
- Lector del informe de liquidaciones (Payments) para el cierre de mes
- Comparador de precios entre marketplaces europeos
- Versión en inglés de los mensajes

## Licencia

[MIT](LICENSE): úsalo, cópialo y modifícalo libremente, también con fines comerciales.

---

Creado por **Sergio Porras** · [Amznboost](https://amznboost.es), agencia de gestión de cuentas de Amazon.

<details>
<summary>🇬🇧 English</summary>

Free, dependency-free Python tools for e-commerce and Amazon sellers (focused on European marketplaces): FBA profit calculator with break-even ACoS, listing checker, backend keyword builder (byte limit aware), Search Term Report analyzer (negatives, harvesting, progressive bid changes), inventory reorder planner, review analyzer, EAN/UPC validator and UTM builder. Reports in Spanish or English are supported. Run any tool with `--help`. MIT licensed.
</details>
