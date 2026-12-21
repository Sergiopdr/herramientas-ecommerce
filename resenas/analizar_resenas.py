#!/usr/bin/env python3
"""
Analizador de reseñas: descubre de qué se queja (y qué valora) tu cliente.

Lee un CSV de reseñas (tuyas o de la competencia, exportadas o copiadas a mano)
y saca las palabras y expresiones que más se repiten en las reseñas negativas
frente a las positivas. Sirve para:
  - encontrar los defectos de una categoría antes de lanzar un producto
  - decidir qué destacar en el título, las viñetas y las imágenes
  - priorizar mejoras de producto o de packaging

Uso:
  python analizar_resenas.py ejemplo_resenas.csv
  python analizar_resenas.py resenas.csv --negativas-hasta 3 --top 20 --min-reseñas 2

Columnas reconocidas (separador , o ;):
  puntuacion | rating | estrellas | stars    → número de 1 a 5
  titulo | title                             → opcional
  texto | comentario | review | body | content
"""
from __future__ import annotations

import argparse
import csv
import re
import sys
import unicodedata
from collections import Counter

VACIAS = set("""
a al algo algun alguna algunas alguno algunos ante antes aqui asi aun aunque bien cada casi como con contra cual
cuando de del desde donde dos e el ella ellas ellos en entre era eran es esa esas ese eso esos esta estaba estan
estar este esto estos fue fueron ha habia han hasta hay he la las le les lo los mas me mi mis mucho muy nada ni no
nos o otra otro para pero poco por porque que quien se ser si sido sin sobre solo son su sus tambien tan tanto te
tiene tienen todo todos tu un una unas uno unos y ya yo vez veces hace hacer hecho cosa cosas producto productos
lo la le estoy esta esto he hemos ha han tengo tenia puede pueden mismo misma dia dias asi mas menos the and
of to is it in for this that with was but not very my on are have
""".split())

COL_PUNTUACION = ("puntuacion", "rating", "estrellas", "stars", "nota", "valoracion")
COL_TITULO = ("titulo", "title")
COL_TEXTO = ("texto", "comentario", "review", "body", "content", "resena", "opinion")


def _norm(s: str) -> str:
    s = unicodedata.normalize("NFD", s.lower())
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


def _tokens(texto: str) -> list[str]:
    return re.findall(r"[a-zñ0-9]+", _norm(texto))


def ngramas(texto: str, n_max: int = 3) -> set[str]:
    """N-gramas (1 a n_max palabras) sin empezar ni acabar en palabra vacía. Uno por reseña."""
    t = _tokens(texto)
    salida = set()
    for n in range(1, n_max + 1):
        for i in range(len(t) - n + 1):
            g = t[i:i + n]
            if g[0] in VACIAS or g[-1] in VACIAS or len(g[0]) < 3 and n == 1:
                continue
            # la negación cambia el sentido: "no cierra" se conserva como bigrama
            salida.add(" ".join(g))
        if n == 1:
            for i in range(len(t) - 1):
                if t[i] == "no" and t[i + 1] not in VACIAS:
                    salida.add(f"no {t[i + 1]}")
    return salida


def _columna(cabeceras: list[str], opciones: tuple) -> str | None:
    for c in cabeceras:
        if _norm(c).strip() in opciones:
            return c
    return None


def leer(ruta: str) -> list[dict]:
    with open(ruta, encoding="utf-8-sig") as f:
        muestra = f.read(4096)
        f.seek(0)
        delim = ";" if muestra.count(";") > muestra.count(",") else ","
        filas = list(csv.DictReader(f, delimiter=delim))
    if not filas:
        return []
    cab = list(filas[0].keys())
    cp, ct, cx = _columna(cab, COL_PUNTUACION), _columna(cab, COL_TITULO), _columna(cab, COL_TEXTO)
    if not cp or not cx:
        raise ValueError(f"Necesito una columna de puntuación y otra de texto. Columnas: {', '.join(cab)}")
    resenas = []
    for f in filas:
        m = re.search(r"\d+(?:[.,]\d+)?", f.get(cp, "") or "")
        if not m:
            continue
        resenas.append({
            "puntuacion": float(m.group(0).replace(",", ".")),
            "texto": " ".join(x for x in [(f.get(ct, "") if ct else ""), f.get(cx, "")] if x).strip(),
        })
    return resenas


def analizar(resenas: list[dict], negativas_hasta: float = 3, top: int = 15, min_resenas: int = 2) -> dict:
    neg = [r for r in resenas if r["puntuacion"] <= negativas_hasta]
    pos = [r for r in resenas if r["puntuacion"] > negativas_hasta]
    c_neg = Counter(g for r in neg for g in ngramas(r["texto"]))
    c_pos = Counter(g for r in pos for g in ngramas(r["texto"]))

    def ranking(principal: Counter, n_principal: int, contraria: Counter, n_contraria: int):
        filas = []
        for g, c in principal.items():
            if c < min_resenas:
                continue
            pct = c / n_principal * 100
            pct_otro = contraria.get(g, 0) / n_contraria * 100 if n_contraria else 0
            filas.append({"expresion": g, "resenas": c, "pct": pct, "pct_contrario": pct_otro,
                          "diferencia": pct - pct_otro, "palabras": len(g.split())})
        # quitar expresiones contenidas en otra más larga con el mismo recuento
        filas.sort(key=lambda x: (-x["diferencia"], -x["palabras"]))
        limpias = []
        for f in filas:
            if any(f["expresion"] in l["expresion"] and f["resenas"] == l["resenas"] for l in limpias):
                continue
            limpias.append(f)
        return [f for f in limpias if f["diferencia"] > 0][:top]

    distribucion = Counter(int(round(r["puntuacion"])) for r in resenas)
    media = sum(r["puntuacion"] for r in resenas) / len(resenas) if resenas else 0
    return {
        "total": len(resenas), "negativas": len(neg), "positivas": len(pos), "media": media,
        "distribucion": {e: distribucion.get(e, 0) for e in range(5, 0, -1)},
        "quejas": ranking(c_neg, len(neg), c_pos, len(pos)) if neg else [],
        "valoraciones": ranking(c_pos, len(pos), c_neg, len(neg)) if pos else [],
        "_neg": neg,
    }


def ejemplo(expresion: str, resenas: list[dict], largo: int = 90) -> str:
    for r in resenas:
        if expresion in " ".join(_tokens(r["texto"])):
            texto = r["texto"]
            pos = _norm(texto).find(expresion.split()[0])
            ini = max(0, pos - 30)
            frag = texto[ini:ini + largo].strip()
            return ("…" if ini else "") + frag + ("…" if ini + largo < len(texto) else "")
    return ""


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Analizador de reseñas de producto")
    p.add_argument("fichero", help="CSV con las reseñas")
    p.add_argument("--negativas-hasta", type=float, default=3, help="Puntuación máxima de una reseña negativa (por defecto 3)")
    p.add_argument("--top", type=int, default=15)
    p.add_argument("--min-resenas", "--min-reseñas", type=int, default=2, help="Mínimo de reseñas en que aparece (por defecto 2)")
    a = p.parse_args(argv)

    try:
        r = analizar(leer(a.fichero), a.negativas_hasta, a.top, a.min_resenas)
    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    if not r["total"]:
        print("No hay reseñas con puntuación en el fichero.")
        return 1

    print(f"{r['total']} reseñas · media {r['media']:.2f} ★ · {r['negativas']} negativas (≤{a.negativas_hasta:g} ★)\n")
    for e, n in r["distribucion"].items():
        barra = "█" * round(n / r["total"] * 40)
        print(f"  {e} ★ {barra} {n}")

    print("\nDE QUÉ SE QUEJAN (más frecuente en negativas que en positivas)")
    for q in r["quejas"]:
        print(f"  · {q['expresion']:28} {q['resenas']:>3} reseñas ({q['pct']:.0f} % de las negativas)")
        ej = ejemplo(q["expresion"], r["_neg"])
        if ej:
            print(f"      «{ej}»")
    print("\nQUÉ VALORAN (más frecuente en positivas)")
    for v in r["valoraciones"]:
        print(f"  · {v['expresion']:28} {v['resenas']:>3} reseñas ({v['pct']:.0f} % de las positivas)")
    print("\nOjo: con pocas reseñas (menos de 50) los porcentajes son orientativos.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
