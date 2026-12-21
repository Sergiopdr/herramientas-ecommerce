#!/usr/bin/env python3
"""
Revisor de listings de Amazon.

Lee un listing en JSON y detecta problemas antes de subirlo:
  - longitudes por encima del límite (título, viñetas, descripción)
  - palabras clave de backend por encima del límite en BYTES (no caracteres)
  - caracteres especiales no permitidos en el título
  - palabras repetidas más de dos veces en el título
  - texto promocional ("envío gratis", "el mejor", "oferta"...)
  - posibles afirmaciones médicas o de salud
  - palabras del backend que ya están en el texto visible (bytes desperdiciados)
  - espacio sin aprovechar en cada campo

Los límites son configurables porque Amazon los cambia y varían por categoría.
Comprueba siempre la guía de estilo vigente de tu categoría y marketplace.

Uso:
  python revisar_listing.py ejemplo_listing.json
  python revisar_listing.py mi_listing.json --titulo-max 150 --vineta-max 500
  python revisar_listing.py mi_listing.json --json

Formato del JSON (todas las claves son opcionales salvo "titulo"):
  {
    "marca": "MiMarca",
    "titulo": "...",
    "vinetas": ["...", "...", "...", "...", "..."],
    "descripcion": "...",
    "backend": "palabras clave separadas por espacios"
  }
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from texto import PALABRAS_VACIAS, bytes_utf8, normalizar, palabras, palabras_normalizadas  # noqa: E402

LIMITES_POR_DEFECTO = {
    "titulo_max": 200,
    "vineta_max": 500,
    "num_vinetas": 5,
    "descripcion_max": 2000,
    "backend_max_bytes": 249,
}

# Caracteres que la política de títulos de Amazon no admite salvo que formen parte de la marca
CARACTERES_PROHIBIDOS_TITULO = set("!$?_{}^¬¦")

TERMINOS_PROMOCIONALES = [
    "envío gratis", "envio gratis", "gratis", "oferta", "descuento", "rebaja", "rebajas",
    "promoción", "promocion", "liquidación", "liquidacion", "black friday", "cyber monday",
    "el mejor", "la mejor", "los mejores", "las mejores", "nº1", "n.º 1", "número 1", "numero 1",
    "top ventas", "más vendido", "mas vendido", "best seller", "bestseller", "barato",
    "100% garantizado", "garantía de devolución", "garantia de devolucion", "free shipping",
    "cheapest", "#1",
]

TERMINOS_SALUD = [
    "cura", "curar", "cure", "tratamiento", "previene", "prevenir", "prevención",
    "elimina el dolor", "antiinflamatorio", "antibacteriano", "antiviral", "antifúngico",
    "desinfecta", "mata el 99", "covid", "coronavirus", "cáncer", "cancer", "diabetes",
    "adelgaza", "quema grasa", "pierde peso", "detox", "clínicamente probado",
    "clinicamente probado", "aprobado por la fda",
]


def _buscar_terminos(texto: str, terminos: list[str]) -> list[str]:
    """Busca términos: los de una palabra, como palabra completa; el resto, como frase."""
    palabras_texto = palabras_normalizadas(texto)
    conjunto = set(palabras_texto)
    texto_unido = " " + " ".join(palabras_texto) + " "
    texto_bruto = normalizar(texto)
    encontrados: list[str] = []
    vistos: list[str] = []
    # primero los términos largos, para no repetir "gratis" si ya salió "envío gratis"
    for t in sorted(terminos, key=len, reverse=True):
        t_n = normalizar(t)
        if any(t_n in v for v in vistos):
            continue
        if t_n.isascii() and t_n.isalnum():
            hallado = t_n in conjunto
        elif t_n.isascii() and all(c.isalnum() or c == " " for c in t_n):
            hallado = f" {t_n} " in texto_unido
        else:
            hallado = t_n in texto_bruto
        if hallado:
            encontrados.append(t)
            vistos.append(t_n)
    return encontrados


def revisar(listing: dict, limites: dict | None = None) -> list[dict]:
    """Devuelve una lista de hallazgos: {nivel, campo, mensaje}."""
    lim = {**LIMITES_POR_DEFECTO, **(limites or {})}
    hallazgos: list[dict] = []

    def add(nivel, campo, mensaje):
        hallazgos.append({"nivel": nivel, "campo": campo, "mensaje": mensaje})

    marca = listing.get("marca", "") or ""
    titulo = listing.get("titulo", "") or ""
    vinetas = listing.get("vinetas", []) or []
    descripcion = listing.get("descripcion", "") or ""
    backend = listing.get("backend", "") or ""

    # ---------- Título ----------
    if not titulo.strip():
        add("ERROR", "titulo", "El título está vacío")
    else:
        n = len(titulo)
        if n > lim["titulo_max"]:
            add("ERROR", "titulo", f"{n} caracteres: supera el límite de {lim['titulo_max']} por {n - lim['titulo_max']}")
        elif n < lim["titulo_max"] * 0.6:
            add("INFO", "titulo", f"{n}/{lim['titulo_max']} caracteres: tienes margen para añadir palabras clave")
        prohibidos = sorted({c for c in titulo if c in CARACTERES_PROHIBIDOS_TITULO and c not in marca})
        if prohibidos:
            add("ERROR", "titulo", f"Caracteres no permitidos en el título: {' '.join(prohibidos)}")
        conteo = Counter(p for p in palabras_normalizadas(titulo) if p not in PALABRAS_VACIAS)
        repetidas = [p for p, c in conteo.items() if c > 2]
        if repetidas:
            add("ERROR", "titulo", f"Palabras repetidas más de 2 veces: {', '.join(repetidas)}")
        if marca and normalizar(marca) not in normalizar(titulo):
            add("AVISO", "titulo", f"El título no incluye la marca «{marca}»")
        mayus = [p for p in palabras(titulo) if len(p) > 3 and p.isupper() and normalizar(p) != normalizar(marca)]
        if len(mayus) >= 3:
            add("AVISO", "titulo", f"Demasiadas palabras en mayúsculas: {', '.join(mayus[:5])}")

    # ---------- Viñetas ----------
    if len(vinetas) < lim["num_vinetas"]:
        add("AVISO", "vinetas", f"Solo hay {len(vinetas)} viñetas de {lim['num_vinetas']} posibles")
    for i, v in enumerate(vinetas, 1):
        n = len(v)
        if not v.strip():
            add("ERROR", f"vineta_{i}", "Viñeta vacía")
            continue
        if n > lim["vineta_max"]:
            add("ERROR", f"vineta_{i}", f"{n} caracteres: supera el límite de {lim['vineta_max']}")
        elif n < lim["vineta_max"] * 0.5:
            add("INFO", f"vineta_{i}", f"{n}/{lim['vineta_max']} caracteres: poco desarrollada")

    # ---------- Descripción ----------
    if descripcion and len(descripcion) > lim["descripcion_max"]:
        add("ERROR", "descripcion", f"{len(descripcion)} caracteres: supera el límite de {lim['descripcion_max']}")

    # ---------- Backend ----------
    if backend:
        b = bytes_utf8(backend)
        if b > lim["backend_max_bytes"]:
            add("ERROR", "backend", f"{b} bytes: supera el límite de {lim['backend_max_bytes']} (Amazon puede ignorar TODO el campo)")
        elif b < lim["backend_max_bytes"] * 0.8:
            add("INFO", "backend", f"{b}/{lim['backend_max_bytes']} bytes: quedan {lim['backend_max_bytes'] - b} bytes sin aprovechar")
        if "," in backend or ";" in backend:
            add("AVISO", "backend", "Usa espacios, no comas ni punto y coma: gastan bytes sin aportar nada")
        visible = set(palabras_normalizadas(" ".join([titulo, *vinetas]), quitar_vacias=True))
        back = palabras_normalizadas(backend)
        duplicadas_visible = sorted({p for p in back if p in visible})
        if duplicadas_visible:
            ahorro = sum(len(p.encode("utf-8")) + 1 for p in duplicadas_visible)
            add("AVISO", "backend", f"Ya están en el título o viñetas ({ahorro} bytes recuperables): {', '.join(duplicadas_visible)}")
        repetidas = sorted(p for p, c in Counter(back).items() if c > 1)
        if repetidas:
            add("AVISO", "backend", f"Palabras repetidas dentro del backend: {', '.join(repetidas)}")
        if marca and normalizar(marca) in back:
            add("AVISO", "backend", "No incluyas tu marca en el backend: ya se indexa")
        vacias = sorted({p for p in back if p in PALABRAS_VACIAS})
        if vacias:
            add("INFO", "backend", f"Palabras vacías que puedes quitar: {', '.join(vacias)}")
    else:
        add("AVISO", "backend", "Las palabras clave de backend están vacías")

    # ---------- Texto promocional y de salud en todo el listing ----------
    campos = {"titulo": titulo, "descripcion": descripcion, "backend": backend}
    campos.update({f"vineta_{i}": v for i, v in enumerate(vinetas, 1)})
    for campo, texto in campos.items():
        promo = _buscar_terminos(texto, TERMINOS_PROMOCIONALES)
        if promo:
            add("ERROR", campo, f"Texto promocional no permitido: {', '.join(promo)}")
        salud = _buscar_terminos(texto, TERMINOS_SALUD)
        if salud:
            add("AVISO", campo, f"Posible afirmación médica o de salud, revísala: {', '.join(salud)}")

    orden = {"ERROR": 0, "AVISO": 1, "INFO": 2}
    hallazgos.sort(key=lambda h: orden[h["nivel"]])
    return hallazgos


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Revisor de listings de Amazon")
    p.add_argument("fichero", help="Fichero JSON con el listing")
    p.add_argument("--titulo-max", type=int, default=LIMITES_POR_DEFECTO["titulo_max"])
    p.add_argument("--vineta-max", type=int, default=LIMITES_POR_DEFECTO["vineta_max"])
    p.add_argument("--num-vinetas", type=int, default=LIMITES_POR_DEFECTO["num_vinetas"])
    p.add_argument("--descripcion-max", type=int, default=LIMITES_POR_DEFECTO["descripcion_max"])
    p.add_argument("--backend-max-bytes", type=int, default=LIMITES_POR_DEFECTO["backend_max_bytes"])
    p.add_argument("--json", action="store_true", help="Salida en JSON")
    a = p.parse_args(argv)

    with open(a.fichero, encoding="utf-8") as f:
        listing = json.load(f)
    hallazgos = revisar(listing, {
        "titulo_max": a.titulo_max, "vineta_max": a.vineta_max, "num_vinetas": a.num_vinetas,
        "descripcion_max": a.descripcion_max, "backend_max_bytes": a.backend_max_bytes,
    })

    if a.json:
        print(json.dumps(hallazgos, ensure_ascii=False, indent=2))
    else:
        iconos = {"ERROR": "✖", "AVISO": "⚠", "INFO": "ℹ"}
        if not hallazgos:
            print("✔ Sin problemas detectados.")
        for h in hallazgos:
            print(f"{iconos[h['nivel']]} [{h['nivel']}] {h['campo']}: {h['mensaje']}")
        n_err = sum(h["nivel"] == "ERROR" for h in hallazgos)
        n_av = sum(h["nivel"] == "AVISO" for h in hallazgos)
        print(f"\nResumen: {n_err} errores, {n_av} avisos")
    return 1 if any(h["nivel"] == "ERROR" for h in hallazgos) else 0


if __name__ == "__main__":
    sys.exit(main())
