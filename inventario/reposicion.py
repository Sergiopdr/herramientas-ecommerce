#!/usr/bin/env python3
"""
Planificador de reposición de inventario (FBA, almacén propio o tienda online).

Para cada SKU calcula:
  - días de cobertura con el stock disponible y con el que está en camino
  - fecha estimada de rotura de stock
  - fecha límite para hacer el pedido al proveedor
  - cuántas unidades pedir (redondeado a cajas completas)

Uso:
  python reposicion.py ejemplo_inventario.csv
  python reposicion.py inventario.csv --dias-objetivo 90 --dias-seguridad 21 --hoy 2026-12-21
  python reposicion.py inventario.csv --salida plan_reposicion.csv

Columnas del CSV (separador , o ;):
  sku                    obligatoria
  stock                  unidades disponibles para vender
  en_camino              unidades en tránsito o en recepción (opcional)
  ventas_30_dias         unidades vendidas en los últimos 30 días
  plazo_dias             días desde que pides hasta que el stock está disponible
                         (fabricación + transporte + recepción en el almacén)
  unidades_caja          unidades por caja master (opcional)

Supuesto: la venta diaria es la media de los últimos 30 días. Si tienes
estacionalidad (Navidad, Prime Day, vuelta al cole), ajusta ventas_30_dias a
lo que esperas vender, no a lo que vendiste.
"""
from __future__ import annotations

import argparse
import csv
import math
import sys
from datetime import date, timedelta


def _num(fila: dict, *claves, defecto=0.0) -> float:
    for c in claves:
        if c in fila and str(fila[c]).strip() != "":
            return float(str(fila[c]).replace(",", "."))
    return defecto


def planificar(fila: dict, hoy: date, dias_objetivo: int = 60, dias_seguridad: int = 14) -> dict:
    sku = fila.get("sku", "").strip()
    stock = _num(fila, "stock", "stock_disponible")
    en_camino = _num(fila, "en_camino", "stock_en_camino")
    ventas_30 = _num(fila, "ventas_30_dias", "ventas_30")
    plazo = int(_num(fila, "plazo_dias", "plazo_proveedor_dias", defecto=30))
    caja = int(_num(fila, "unidades_caja", defecto=1)) or 1

    r = {"sku": sku, "stock": stock, "en_camino": en_camino, "venta_diaria": ventas_30 / 30,
         "plazo_dias": plazo, "cobertura_dias": None, "cobertura_total_dias": None,
         "fecha_rotura": "", "fecha_limite_pedido": "", "unidades_a_pedir": 0, "estado": ""}

    if ventas_30 <= 0:
        r["estado"] = "SIN VENTAS"
        return r

    vd = r["venta_diaria"]
    total = stock + en_camino
    r["cobertura_dias"] = stock / vd
    r["cobertura_total_dias"] = total / vd
    rotura = hoy + timedelta(days=math.floor(r["cobertura_total_dias"]))
    limite = rotura - timedelta(days=plazo + dias_seguridad)
    r["fecha_rotura"] = rotura.isoformat()
    r["fecha_limite_pedido"] = limite.isoformat()

    # Cantidad para cubrir el plazo de llegada + los días objetivo, descontando lo que ya hay
    necesario = vd * (plazo + dias_objetivo + dias_seguridad) - total
    r["unidades_a_pedir"] = max(0, math.ceil(necesario / caja) * caja)

    dias_para_limite = (limite - hoy).days
    if stock <= 0:
        r["estado"] = "AGOTADO"
    elif dias_para_limite < 0:
        r["estado"] = "URGENTE"
    elif dias_para_limite <= 14:
        r["estado"] = "PEDIR PRONTO"
    else:
        r["estado"] = "OK"
    if r["estado"] == "OK":
        r["unidades_a_pedir"] = 0
    return r


def leer_csv(ruta: str) -> list[dict]:
    with open(ruta, encoding="utf-8-sig") as f:
        muestra = f.read(4096)
        f.seek(0)
        delim = ";" if muestra.count(";") > muestra.count(",") else ","
        return [{(k or "").strip().lower(): (v or "").strip() for k, v in fila.items()}
                for fila in csv.DictReader(f, delimiter=delim)]


ORDEN_ESTADO = {"AGOTADO": 0, "URGENTE": 1, "PEDIR PRONTO": 2, "OK": 3, "SIN VENTAS": 4}


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Planificador de reposición de inventario")
    p.add_argument("fichero", help="CSV con el inventario")
    p.add_argument("--dias-objetivo", type=int, default=60, help="Días de venta que quieres cubrir con el pedido (por defecto 60)")
    p.add_argument("--dias-seguridad", type=int, default=14, help="Colchón de seguridad en días (por defecto 14)")
    p.add_argument("--hoy", help="Fecha de referencia AAAA-MM-DD (por defecto, hoy)")
    p.add_argument("--salida", help="Guardar el plan en este CSV")
    a = p.parse_args(argv)

    hoy = date.fromisoformat(a.hoy) if a.hoy else date.today()
    plan = [planificar(f, hoy, a.dias_objetivo, a.dias_seguridad) for f in leer_csv(a.fichero)]
    plan.sort(key=lambda r: (ORDEN_ESTADO[r["estado"]], r["fecha_limite_pedido"] or "9999"))

    print(f"Plan de reposición a {hoy.isoformat()} (objetivo {a.dias_objetivo} días, seguridad {a.dias_seguridad} días)\n")
    print(f"{'SKU':18} {'ESTADO':13} {'COBERT.':>8} {'ROTURA':>11} {'PEDIR ANTES':>12} {'UNIDADES':>9}")
    for r in plan:
        cob = f"{r['cobertura_total_dias']:.0f} d" if r["cobertura_total_dias"] is not None else "—"
        print(f"{r['sku'][:18]:18} {r['estado']:13} {cob:>8} {r['fecha_rotura'] or '—':>11} "
              f"{r['fecha_limite_pedido'] or '—':>12} {r['unidades_a_pedir'] or '—':>9}")

    if a.salida:
        with open(a.salida, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=list(plan[0].keys()), delimiter=";")
            w.writeheader()
            for r in plan:
                w.writerow({k: (f"{v:.1f}".replace(".", ",") if isinstance(v, float) else v) for k, v in r.items()})
        print(f"\nPlan guardado en {a.salida}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
