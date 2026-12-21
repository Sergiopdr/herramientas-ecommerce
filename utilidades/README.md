# Utilidades

## Validador de EAN / UPC / GTIN — `validar_ean.py`

```bash
python validar_ean.py 8412345678905 036000291452
python validar_ean.py --calcular 841234567890        # te devuelve el código con su dígito de control
python validar_ean.py --fichero codigos.txt
```

Comprueba la longitud y el dígito de control de EAN-8, UPC-A, EAN-13 y GTIN-14. Avisa si un EAN-13 empieza por 20-29 (códigos de uso interno, que no sirven para vender en marketplaces).

Un dígito de control correcto **no** significa que el código esté registrado a tu nombre en GS1: Amazon puede comprobarlo.

## Generador de enlaces UTM — `generar_utm.py`

```bash
python generar_utm.py https://mitienda.com/producto --fuente instagram --medio social --campana navidad-2026
python generar_utm.py --lote campanas.csv
```

Normaliza los valores (minúsculas, sin acentos, con guiones) para que "Instagram" e "instagram" no aparezcan como dos fuentes distintas en Analytics. Conserva los parámetros que ya tenía la URL y sustituye los UTM antiguos.

Para enviar tráfico externo a Amazon, usa Amazon Attribution: los UTM no se ven en Seller Central.
