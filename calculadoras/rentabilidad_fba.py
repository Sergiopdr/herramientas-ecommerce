#!/usr/bin/env python3
"""
Calculadora de rentabilidad para Amazon FBA (y para cualquier marketplace con comisión).

Calcula, para un precio de venta con IVA incluido:
  - beneficio por unidad, margen y ROI
  - ACoS de equilibrio (el ACoS a partir del cual la venta con publicidad pierde dinero)
  - CPC máximo rentable, si indicas la tasa de conversión
  - el precio necesario para alcanzar un margen objetivo

No incluye tablas de tarifas de Amazon porque cambian a menudo: introduce tú la
tarifa FBA y el porcentaje de comisión de tu categoría (los ves en la calculadora
de ingresos de Seller Central o en la página de tarifas de tu marketplace).

Supuestos:
  - El precio que introduces incluye IVA (como se muestra en amazon.es, .de, .fr...).
  - La comisión por referencia se aplica sobre el precio total con IVA.
  - Las tarifas y costes se introducen SIN IVA (si estás dado de alta en IVA,
    el IVA soportado se recupera). Si no recuperas IVA, súmalo tú a cada coste.

Uso:
  python rentabilidad_fba.py --precio 24.99 --coste 5.20 --fba 3.45
  python rentabilidad_fba.py --precio 24.99 --coste 5.20 --fba 3.45 --comision 15 --iva 21 --publicidad 1.50 --cvr 12
  python rentabilidad_fba.py --coste 5.20 --fba 3.45 --margen-objetivo 25
"""
from __future__ import annotations

import argparse
import json
import sys


def calcular(
    precio: float,
    coste: float,
    tarifa_fba: float,
    comision_pct: float = 15.0,
    iva_pct: float = 21.0,
    publicidad_unidad: float = 0.0,
    otros: float = 0.0,
    cvr_pct: float | None = None,
) -> dict:
    """Devuelve el desglose de rentabilidad de una unidad vendida."""
    if precio <= 0:
        raise ValueError("El precio debe ser mayor que 0")
    if comision_pct < 0 or iva_pct < 0:
        raise ValueError("La comisión y el IVA no pueden ser negativos")

    precio_sin_iva = precio / (1 + iva_pct / 100)
    iva = precio - precio_sin_iva
    comision = precio * comision_pct / 100
    beneficio_antes_publi = precio_sin_iva - comision - tarifa_fba - coste - otros
    beneficio = beneficio_antes_publi - publicidad_unidad

    resultado = {
        "precio_con_iva": precio,
        "iva": iva,
        "precio_sin_iva": precio_sin_iva,
        "comision": comision,
        "tarifa_fba": tarifa_fba,
        "coste_producto": coste,
        "otros_costes": otros,
        "publicidad_por_unidad": publicidad_unidad,
        "beneficio_antes_publicidad": beneficio_antes_publi,
        "beneficio": beneficio,
        "margen_pct": beneficio / precio_sin_iva * 100,
        "roi_pct": (beneficio / coste * 100) if coste > 0 else None,
        # Amazon Ads calcula el ACoS sobre las ventas con IVA
        "acos_equilibrio_pct": max(beneficio_antes_publi, 0) / precio * 100,
    }
    if cvr_pct is not None:
        if not 0 < cvr_pct <= 100:
            raise ValueError("La tasa de conversión debe estar entre 0 y 100")
        # Con CVR clics por venta = 100 / CVR; el CPC máximo reparte el beneficio entre esos clics
        resultado["cpc_maximo"] = max(beneficio_antes_publi, 0) * cvr_pct / 100
    return resultado


def precio_para_margen(
    margen_objetivo_pct: float,
    coste: float,
    tarifa_fba: float,
    comision_pct: float = 15.0,
    iva_pct: float = 21.0,
    publicidad_unidad: float = 0.0,
    otros: float = 0.0,
) -> float:
    """Precio con IVA necesario para lograr un margen (sobre precio sin IVA)."""
    m = margen_objetivo_pct / 100
    c = comision_pct / 100
    divisor = (1 - m) / (1 + iva_pct / 100) - c
    if divisor <= 0:
        raise ValueError(
            "Ese margen es imposible con esta comisión e IVA: baja el margen objetivo"
        )
    fijos = coste + tarifa_fba + publicidad_unidad + otros
    return fijos / divisor


def _fmt(valor, sufijo=" €") -> str:
    if valor is None:
        return "n/d"
    return f"{valor:,.2f}{sufijo}".replace(",", "X").replace(".", ",").replace("X", ".")


def imprimir(r: dict) -> None:
    filas = [
        ("Precio de venta (con IVA)", _fmt(r["precio_con_iva"])),
        ("  − IVA", _fmt(r["iva"])),
        ("Precio sin IVA", _fmt(r["precio_sin_iva"])),
        ("  − Comisión por referencia", _fmt(r["comision"])),
        ("  − Tarifa FBA", _fmt(r["tarifa_fba"])),
        ("  − Coste del producto", _fmt(r["coste_producto"])),
        ("  − Otros costes", _fmt(r["otros_costes"])),
        ("Beneficio antes de publicidad", _fmt(r["beneficio_antes_publicidad"])),
        ("  − Publicidad por unidad", _fmt(r["publicidad_por_unidad"])),
        ("BENEFICIO POR UNIDAD", _fmt(r["beneficio"])),
        ("Margen (sobre precio sin IVA)", _fmt(r["margen_pct"], " %")),
        ("ROI (sobre coste de producto)", _fmt(r["roi_pct"], " %")),
        ("ACoS de equilibrio", _fmt(r["acos_equilibrio_pct"], " %")),
    ]
    if "cpc_maximo" in r:
        filas.append(("CPC máximo rentable", _fmt(r["cpc_maximo"])))
    ancho = max(len(f[0]) for f in filas)
    for etiqueta, valor in filas:
        print(f"{etiqueta.ljust(ancho)}  {valor.rjust(12)}")
    if r["beneficio"] < 0:
        print("\n⚠  Pierdes dinero en cada unidad con estos números.")


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Calculadora de rentabilidad FBA")
    p.add_argument("--precio", type=float, help="Precio de venta con IVA")
    p.add_argument("--coste", type=float, required=True, help="Coste del producto puesto en Amazon (sin IVA)")
    p.add_argument("--fba", type=float, required=True, help="Tarifa de logística FBA por unidad (sin IVA)")
    p.add_argument("--comision", type=float, default=15.0, help="Comisión por referencia en %% (por defecto 15)")
    p.add_argument("--iva", type=float, default=21.0, help="IVA del país en %% (por defecto 21, España)")
    p.add_argument("--publicidad", type=float, default=0.0, help="Gasto en publicidad por unidad vendida")
    p.add_argument("--otros", type=float, default=0.0, help="Otros costes por unidad (almacenaje, envío al almacén...)")
    p.add_argument("--cvr", type=float, help="Tasa de conversión en %% para calcular el CPC máximo")
    p.add_argument("--margen-objetivo", type=float, help="Calcula el precio necesario para este margen en %%")
    p.add_argument("--json", action="store_true", help="Salida en JSON")
    a = p.parse_args(argv)

    try:
        if a.margen_objetivo is not None:
            precio = precio_para_margen(
                a.margen_objetivo, a.coste, a.fba, a.comision, a.iva, a.publicidad, a.otros
            )
            if a.json:
                print(json.dumps({"precio_necesario": round(precio, 2)}))
            else:
                print(f"Para un margen del {a.margen_objetivo:g} % necesitas vender a {_fmt(precio)} (IVA incluido).\n")
                imprimir(calcular(precio, a.coste, a.fba, a.comision, a.iva, a.publicidad, a.otros, a.cvr))
            return 0
        if a.precio is None:
            p.error("indica --precio o --margen-objetivo")
        r = calcular(a.precio, a.coste, a.fba, a.comision, a.iva, a.publicidad, a.otros, a.cvr)
    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1

    if a.json:
        print(json.dumps({k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()}, ensure_ascii=False, indent=2))
    else:
        imprimir(r)
    return 0


if __name__ == "__main__":
    sys.exit(main())
