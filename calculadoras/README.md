# Calculadora de rentabilidad FBA

Calcula cuánto ganas de verdad con cada unidad vendida en Amazon (o en cualquier marketplace con comisión).

```bash
python rentabilidad_fba.py --precio 24.99 --coste 5.20 --fba 3.45
python rentabilidad_fba.py --precio 24.99 --coste 5.20 --fba 3.45 --comision 15 --iva 21 --publicidad 1.50 --cvr 12
python rentabilidad_fba.py --coste 5.20 --fba 3.45 --margen-objetivo 25     # ¿a qué precio tengo que vender?
python rentabilidad_fba.py --precio 24.99 --coste 5.20 --fba 3.45 --json    # para usarlo desde otro programa
```

| Opción | Qué es |
|---|---|
| `--precio` | Precio de venta **con IVA** |
| `--coste` | Coste del producto puesto en el almacén de Amazon (fabricación, transporte, aduanas), sin IVA |
| `--fba` | Tarifa de logística FBA por unidad, sin IVA |
| `--comision` | Comisión por referencia de tu categoría, en % (por defecto 15) |
| `--iva` | IVA del marketplace, en % (por defecto 21) |
| `--publicidad` | Gasto en publicidad por unidad vendida (gasto total en Ads ÷ unidades totales) |
| `--otros` | Otros costes por unidad: almacenamiento, envío a Amazon, embalaje… |
| `--cvr` | Tasa de conversión en %, para calcular el CPC máximo |
| `--margen-objetivo` | Calcula el precio necesario para conseguir ese margen |

## Qué significa cada resultado

- **Margen:** beneficio ÷ precio sin IVA.
- **ROI:** beneficio ÷ coste del producto. Cuánto te devuelve cada euro invertido en stock.
- **ACoS de equilibrio:** si el ACoS de una campaña supera esta cifra, cada venta con publicidad te hace perder dinero. Se calcula sobre el precio con IVA, como lo calcula Amazon Ads.
- **CPC máximo rentable:** lo máximo que puedes pagar por clic sin perder dinero, con tu tasa de conversión.

## Supuestos

- La comisión por referencia se aplica sobre el precio total con IVA.
- Las tarifas se introducen sin IVA porque, si estás dado de alta en IVA, lo recuperas. Si no es tu caso, súmalo a cada coste.
- No incluye tablas de tarifas porque Amazon las cambia a menudo. Consulta las tuyas en la calculadora de ingresos de Seller Central.
