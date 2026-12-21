"""Utilidades de texto compartidas por las herramientas de listing."""
from __future__ import annotations

import re
import unicodedata

# Palabras vacías habituales en español, inglés, portugués, catalán, francés e italiano.
# Amazon no las necesita en las palabras clave de backend.
PALABRAS_VACIAS = {
    # español
    "a", "al", "ante", "con", "de", "del", "el", "en", "es", "la", "las", "lo", "los",
    "para", "por", "que", "se", "sin", "su", "sus", "un", "una", "unas", "unos", "y", "o", "u",
    "e", "muy", "mas", "más",
    # inglés
    "an", "and", "the", "for", "of", "with", "to", "in", "on", "by", "or", "is", "it", "at",
    # portugués / catalán / francés / italiano (las más frecuentes)
    "da", "do", "das", "dos", "com", "na", "no", "per", "amb", "els", "les", "des", "du",
    "et", "le", "il", "di", "e",
}

PATRON_PALABRA = re.compile(r"[0-9A-Za-zÀ-ÖØ-öø-ÿ]+(?:[-'][0-9A-Za-zÀ-ÖØ-öø-ÿ]+)*")


def quitar_acentos(texto: str) -> str:
    return "".join(
        c for c in unicodedata.normalize("NFD", texto) if unicodedata.category(c) != "Mn"
    )


def normalizar(palabra: str) -> str:
    """Minúsculas y sin acentos, para comparar palabras."""
    return quitar_acentos(palabra.lower())


def palabras(texto: str) -> list[str]:
    """Devuelve las palabras de un texto tal y como aparecen."""
    return PATRON_PALABRA.findall(texto or "")


def palabras_normalizadas(texto: str, quitar_vacias: bool = False) -> list[str]:
    salida = [normalizar(p) for p in palabras(texto)]
    if quitar_vacias:
        salida = [p for p in salida if p not in PALABRAS_VACIAS]
    return salida


def bytes_utf8(texto: str) -> int:
    return len((texto or "").encode("utf-8"))
