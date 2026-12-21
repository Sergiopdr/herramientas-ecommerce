#!/usr/bin/env python3
"""
Generador de palabras clave de backend (Search Terms) para Amazon.

A partir de una lista de palabras clave candidatas (ordenadas por prioridad):
  1. separa las frases en palabras sueltas (Amazon combina palabras en cualquier orden)
  2. quita las que ya están en el título o las viñetas
  3. quita duplicados, palabras vacías y tu marca
  4. rellena el campo hasta el límite de bytes, por orden de prioridad

Recuerda: el límite es en BYTES UTF-8, no en caracteres. Una "ñ" o una vocal con
tilde ocupa 2 bytes.

Uso:
  python backend_keywords.py candidatas.txt
  python backend_keywords.py candidatas.txt --listing ejemplo_listing.json
  python backend_keywords.py candidatas.txt --listing ejemplo_listing.json --limite-bytes 249

candidatas.txt: una palabra clave o frase por línea (también vale separado por comas).
Las primeras líneas tienen más prioridad.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from texto import PALABRAS_VACIAS, bytes_utf8, normalizar, palabras, palabras_normalizadas  # noqa: E402


def generar(
    candidatas: list[str],
    texto_visible: str = "",
    marca: str = "",
    limite_bytes: int = 249,
) -> dict:
    visibles = set(palabras_normalizadas(texto_visible))
    marca_n = set(palabras_normalizadas(marca))

    elegidas: list[str] = []
    vistas: set[str] = set()
    descartadas = {"ya_en_listing": [], "duplicada": [], "vacia_o_marca": [], "no_cabe": []}
    usados = 0

    for frase in candidatas:
        for palabra in palabras(frase):
            clave = normalizar(palabra)
            original = palabra.lower()
            if clave in vistas:
                if original not in descartadas["duplicada"]:
                    descartadas["duplicada"].append(original)
                continue
            vistas.add(clave)
            if clave in PALABRAS_VACIAS or clave in marca_n:
                descartadas["vacia_o_marca"].append(original)
                continue
            if clave in visibles:
                descartadas["ya_en_listing"].append(original)
                continue
            coste = bytes_utf8(original) + (1 if elegidas else 0)
            if usados + coste > limite_bytes:
                descartadas["no_cabe"].append(original)
                continue
            elegidas.append(original)
            usados += coste

    resultado = " ".join(elegidas)
    return {
        "backend": resultado,
        "bytes": bytes_utf8(resultado),
        "limite_bytes": limite_bytes,
        "palabras": len(elegidas),
        "descartadas": descartadas,
    }


def leer_candidatas(ruta: str) -> list[str]:
    with open(ruta, encoding="utf-8") as f:
        contenido = f.read()
    trozos = []
    for linea in contenido.splitlines():
        trozos.extend(t.strip() for t in linea.split(","))
    return [t for t in trozos if t and not t.startswith("#")]


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Generador de palabras clave de backend para Amazon")
    p.add_argument("candidatas", help="Fichero de texto con palabras clave candidatas (una por línea)")
    p.add_argument("--listing", help="JSON del listing (para quitar lo que ya está en título y viñetas)")
    p.add_argument("--marca", default="", help="Tu marca (se excluye del backend)")
    p.add_argument("--limite-bytes", type=int, default=249)
    p.add_argument("--json", action="store_true")
    a = p.parse_args(argv)

    texto_visible, marca = "", a.marca
    if a.listing:
        with open(a.listing, encoding="utf-8") as f:
            listing = json.load(f)
        texto_visible = " ".join([listing.get("titulo", ""), *listing.get("vinetas", [])])
        marca = marca or listing.get("marca", "")

    r = generar(leer_candidatas(a.candidatas), texto_visible, marca, a.limite_bytes)
    if a.json:
        print(json.dumps(r, ensure_ascii=False, indent=2))
        return 0

    print(f"Backend ({r['bytes']}/{r['limite_bytes']} bytes, {r['palabras']} palabras):\n")
    print(r["backend"])
    etiquetas = {
        "ya_en_listing": "Ya están en título/viñetas",
        "duplicada": "Duplicadas",
        "vacia_o_marca": "Palabras vacías o marca",
        "no_cabe": "No caben (pásalas a otro campo o prioriza)",
    }
    for clave, lista in r["descartadas"].items():
        if lista:
            print(f"\n{etiquetas[clave]} ({len(lista)}): {', '.join(lista)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
