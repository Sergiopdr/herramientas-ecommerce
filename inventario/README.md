# Planificador de reposición

Te dice qué SKU se van a quedar sin stock, cuándo tienes que hacer el pedido al proveedor y cuántas unidades pedir.

```bash
python reposicion.py ejemplo_inventario.csv
python reposicion.py inventario.csv --dias-objetivo 90 --dias-seguridad 21 --salida plan.csv
```

Columnas del CSV: `sku`, `stock`, `en_camino` (opcional), `ventas_30_dias`, `plazo_dias` y `unidades_caja` (opcional).

`plazo_dias` es el tiempo total desde que haces el pedido hasta que puedes vender: fabricación + transporte + recepción en el almacén de Amazon (que en temporada alta puede ser de varias semanas).

Ejemplo de salida:

```
SKU                ESTADO         COBERT.      ROTURA  PEDIR ANTES  UNIDADES
FUNDA-NEOPRENO     AGOTADO            0 d  2026-12-21   2026-11-07       150
BOT-1L-AZUL        URGENTE           12 d  2027-01-02   2026-11-04       552
BOT-750-NEGRA      URGENTE           41 d  2027-01-30   2026-12-02       816
TAPON-REPUESTO     OK               400 d  2028-01-25   2027-12-12         —
BOT-500-ROSA       SIN VENTAS           —           —            —         —
```

| Estado | Significado |
|---|---|
| AGOTADO | Sin stock disponible |
| URGENTE | Ya se ha pasado la fecha límite de pedido: vas a tener rotura |
| PEDIR PRONTO | La fecha límite llega en menos de 14 días |
| OK | Tienes cobertura suficiente |
| SIN VENTAS | Sin ventas en 30 días: revisa si es exceso de stock |

La venta diaria es la media de 30 días. Si se acerca un pico (Navidad, Prime Day), pon en `ventas_30_dias` lo que esperas vender, no lo que vendiste.
