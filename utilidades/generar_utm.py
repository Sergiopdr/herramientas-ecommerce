#!/usr/bin/env python3
"""
Generador de enlaces con parámetros UTM.

Crea enlaces etiquetados para saber en Google Analytics (o en tu tienda) de qué
campaña, red social o newsletter viene cada visita y cada venta. Normaliza los
valores (minúsculas, sin acentos, guiones en lugar de espacios) para que no
aparezcan "Instagram" e "instagram" como dos fuentes distintas.

Uso:
  python generar_utm.py https://mitienda.com/producto --fuente instagram --medio social --campana navidad-2026
  python generar_utm.py https://mitienda.com --fuente newsletter --medio email --campana "Black Friday" --contenido boton-superior
  python generar_utm.py --lote campanas.csv      (columnas: url,fuente,medio,campana,termino,contenido)

Nota: para tráfico hacia Amazon, Amazon usa su propio sistema de atribución
(Amazon Attribution / Brand Referral Bonus); los UTM no aparecen en Seller Central.
"""
from __future__ import annotations

import argparse
import csv
import re
import sys
import unicodedata
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

CAMPOS = {"fuente": "utm_source", "medio": "utm_medium", "campana": "utm_campaign",
          "termino": "utm_term", "contenido": "utm_content"}


def normalizar_valor(v: str) -> str:
    v = unicodedata.normalize("NFD", v.strip().lower())
    v = "".join(c for c in v if unicodedata.category(c) != "Mn")
    v = re.sub(r"[^a-z0-9_.-]+", "-", v)
    return re.sub(r"-{2,}", "-", v).strip("-")


def generar(url: str, fuente: str, medio: str, campana: str,
            termino: str = "", contenido: str = "", normalizar: bool = True) -> str:
    if not url.startswith(("http://", "https://")):
        raise ValueError(f"La URL debe empezar por http:// o https://: {url}")
    if not (fuente and medio and campana):
        raise ValueError("fuente, medio y campaña son obligatorios")
    partes = urlsplit(url)
    existentes = [(k, v) for k, v in parse_qsl(partes.query, keep_blank_values=True) if not k.startswith("utm_")]
    valores = {"fuente": fuente, "medio": medio, "campana": campana, "termino": termino, "contenido": contenido}
    utm = [(CAMPOS[k], normalizar_valor(v) if normalizar else v) for k, v in valores.items() if v]
    return urlunsplit((partes.scheme, partes.netloc, partes.path, urlencode(existentes + utm), partes.fragment))


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Generador de enlaces UTM")
    p.add_argument("url", nargs="?")
    p.add_argument("--fuente", help="utm_source: instagram, google, newsletter...")
    p.add_argument("--medio", help="utm_medium: social, cpc, email...")
    p.add_argument("--campana", help="utm_campaign: navidad-2026, lanzamiento...")
    p.add_argument("--termino", default="", help="utm_term (opcional)")
    p.add_argument("--contenido", default="", help="utm_content (opcional): para distinguir anuncios o botones")
    p.add_argument("--sin-normalizar", action="store_true", help="Respeta mayúsculas y acentos")
    p.add_argument("--lote", help="CSV con columnas url,fuente,medio,campana,termino,contenido")
    a = p.parse_args(argv)

    try:
        if a.lote:
            with open(a.lote, encoding="utf-8-sig") as f:
                for fila in csv.DictReader(f):
                    print(generar(fila["url"], fila["fuente"], fila["medio"], fila["campana"],
                                  fila.get("termino", ""), fila.get("contenido", ""), not a.sin_normalizar))
            return 0
        if not a.url:
            p.error("indica una URL o --lote")
        print(generar(a.url, a.fuente or "", a.medio or "", a.campana or "", a.termino, a.contenido, not a.sin_normalizar))
    except (ValueError, KeyError) as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
