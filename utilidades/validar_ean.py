#!/usr/bin/env python3
"""
Validador de códigos EAN / UPC / GTIN.

Comprueba el dígito de control de códigos GTIN-8, UPC-A (GTIN-12), EAN-13
(GTIN-13) y GTIN-14, y puede calcular el dígito que falta. Útil antes de dar
de alta productos en Amazon, Google Merchant Center o tu tienda.

Ojo: un dígito de control correcto no garantiza que el código esté registrado
a tu nombre en GS1. Amazon puede comprobarlo contra la base de datos de GS1.

Uso:
  python validar_ean.py 8412345678905
  python validar_ean.py 8412345678905 036000291452 12345678
  python validar_ean.py --calcular 841234567890        (devuelve el código completo)
  python validar_ean.py --fichero codigos.txt          (uno por línea)
"""
from __future__ import annotations

import argparse
import sys

TIPOS = {8: "GTIN-8 (EAN-8)", 12: "GTIN-12 (UPC-A)", 13: "GTIN-13 (EAN-13)", 14: "GTIN-14"}


def digito_control(cuerpo: str) -> int:
    """Calcula el dígito de control GS1 para el código sin su último dígito."""
    if not cuerpo.isdigit():
        raise ValueError("Solo se admiten dígitos")
    total = 0
    # desde la derecha: posiciones impares x3, pares x1
    for i, d in enumerate(reversed(cuerpo)):
        total += int(d) * (3 if i % 2 == 0 else 1)
    return (10 - total % 10) % 10


def validar(codigo: str) -> dict:
    c = codigo.strip().replace(" ", "").replace("-", "")
    r = {"codigo": c, "valido": False, "tipo": None, "motivo": ""}
    if not c.isdigit():
        r["motivo"] = "Contiene caracteres que no son dígitos"
        return r
    if len(c) not in TIPOS:
        r["motivo"] = f"Longitud {len(c)}: debe tener 8, 12, 13 o 14 dígitos"
        return r
    r["tipo"] = TIPOS[len(c)]
    esperado = digito_control(c[:-1])
    if int(c[-1]) != esperado:
        r["motivo"] = f"Dígito de control incorrecto: termina en {c[-1]}, debería ser {esperado}"
        return r
    r["valido"] = True
    if len(c) == 13 and c.startswith(("20", "21", "22", "23", "24", "25", "26", "27", "28", "29")):
        r["motivo"] = "Válido, pero el prefijo 20-29 es de uso interno: no sirve para vender en marketplaces"
    elif len(c) == 13 and c.startswith("84"):
        r["motivo"] = "Válido (prefijo 84: GS1 España)"
    else:
        r["motivo"] = "Válido"
    return r


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Validador de códigos EAN/UPC/GTIN")
    p.add_argument("codigos", nargs="*", help="Códigos a validar")
    p.add_argument("--calcular", metavar="CUERPO", help="Calcula el dígito de control y devuelve el código completo")
    p.add_argument("--fichero", help="Fichero con un código por línea")
    a = p.parse_args(argv)

    if a.calcular:
        try:
            print(a.calcular + str(digito_control(a.calcular)))
            return 0
        except ValueError as e:
            print(f"Error: {e}", file=sys.stderr)
            return 1

    codigos = list(a.codigos)
    if a.fichero:
        with open(a.fichero, encoding="utf-8") as f:
            codigos += [l.strip() for l in f if l.strip()]
    if not codigos:
        p.error("indica al menos un código, --fichero o --calcular")

    errores = 0
    for c in codigos:
        r = validar(c)
        errores += not r["valido"]
        print(f"{'✔' if r['valido'] else '✖'} {r['codigo']:15} {r['tipo'] or '':18} {r['motivo']}")
    if len(codigos) > 1:
        print(f"\n{len(codigos) - errores} válidos, {errores} con errores")
    return 1 if errores else 0


if __name__ == "__main__":
    sys.exit(main())
