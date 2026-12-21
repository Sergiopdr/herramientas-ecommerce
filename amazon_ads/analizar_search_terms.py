#!/usr/bin/env python3
"""
Analizador del informe de términos de búsqueda (Search Term Report) de Amazon Ads.

Lee el informe tal cual lo descargas (.xlsx o .csv, en español o en inglés) y propone:

  Por término de búsqueda
    - NEGATIVIZAR: muchos clics y ningún pedido
    - COSECHAR: vende con ACoS por debajo del objetivo y aún no está en exacta
    - VIGILAR: vende, pero con ACoS por encima del objetivo

  Por segmentación (palabra clave o producto al que pujas)
    - SUBIR / BAJAR PUJA en un porcentaje PROGRESIVO (por defecto, máximo ±10 %),
      nunca saltos bruscos
    - SIN DATOS SUFICIENTES cuando aún no hay clics para decidir

Son propuestas para revisar, no órdenes. La herramienta no se conecta a Amazon
ni cambia nada en tu cuenta.

Uso:
  python analizar_search_terms.py informe.xlsx --acos-objetivo 30
  python analizar_search_terms.py ejemplo_search_terms.csv --acos-objetivo 30 --min-clics 12 --salida resultados/
  python analizar_search_terms.py informe.csv --mapa gasto="Inversión (EUR)"

Columnas que reconoce automáticamente (español e inglés): término de búsqueda,
campaña, grupo de anuncios, segmentación, tipo de concordancia, impresiones,
clics, gasto, ventas de 7 días y pedidos de 7 días. Si tu informe usa otro
nombre, indícalo con --mapa campo="Nombre de la columna".
"""
from __future__ import annotations

import argparse
import csv
import os
import re
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lector_tablas import a_numero, leer_tabla, normalizar_cabecera  # noqa: E402

# Por cada campo, nombres posibles de columna, del más específico al más genérico
COLUMNAS = {
    "termino": ["customer search term", "termino de busqueda de cliente", "termino de busqueda del cliente",
                "termino de busqueda", "search term"],
    "campana": ["campaign name", "nombre de la campana", "campana", "campaign"],
    "grupo": ["ad group name", "nombre del grupo de anuncios", "grupo de anuncios", "ad group"],
    "segmentacion": ["targeting", "segmentacion", "palabra clave", "keyword"],
    "concordancia": ["match type", "tipo de concordancia", "concordancia"],
    "impresiones": ["impressions", "impresiones"],
    "clics": ["clicks", "clics"],
    "gasto": ["spend", "gasto", "inversion", "coste", "cost"],
    "ventas": ["7 day total sales", "ventas totales de 7 dias", "ventas totales en 7 dias",
               "total de ventas de 7 dias", "ventas de 7 dias", "14 day total sales", "total sales",
               "ventas totales", "sales", "ventas"],
    "pedidos": ["7 day total orders", "total de pedidos de 7 dias", "pedidos totales de 7 dias",
                "pedidos de 7 dias", "14 day total orders", "total orders", "pedidos totales", "orders", "pedidos"],
}
OBLIGATORIAS = ["termino", "clics", "gasto", "ventas", "pedidos"]
PATRON_ASIN = re.compile(r"^b0[a-z0-9]{8}$", re.I)


def detectar_columnas(cabeceras: list[str], mapa_manual: dict | None = None) -> dict:
    normalizadas = {c: normalizar_cabecera(c) for c in cabeceras}
    resultado: dict[str, str] = {}
    usadas: set[str] = set()
    for campo, mapa in (mapa_manual or {}).items():
        resultado[campo] = mapa
        usadas.add(mapa)
    for campo, candidatos in COLUMNAS.items():
        if campo in resultado:
            continue
        elegida = None
        for cand in candidatos:  # 1º coincidencia exacta
            elegida = next((c for c, n in normalizadas.items() if n == cand and c not in usadas), None)
            if elegida:
                break
        if not elegida:
            for cand in candidatos:  # 2º la cabecera contiene el candidato
                elegida = next((c for c, n in normalizadas.items()
                                if cand in n and c not in usadas
                                and "acos" not in n and "roas" not in n and "tasa" not in n and "rate" not in n
                                and "otros" not in n and "other" not in n and "por clic" not in n
                                and "per click" not in n),
                               None)
                if elegida:
                    break
        if elegida:
            resultado[campo] = elegida
            usadas.add(elegida)
    faltan = [c for c in OBLIGATORIAS if c not in resultado]
    if faltan:
        raise ValueError(
            "No encuentro estas columnas: " + ", ".join(faltan)
            + ". Columnas del fichero: " + ", ".join(cabeceras)
            + ". Usa --mapa campo=\"Nombre de la columna\"."
        )
    return resultado


def _acos(gasto: float, ventas: float) -> float | None:
    return gasto / ventas * 100 if ventas > 0 else None


def analizar(filas: list[dict], acos_objetivo: float, min_clics: int = 10,
             min_pedidos_cosecha: int = 2, paso_max_pct: float = 10.0,
             mapa_manual: dict | None = None) -> dict:
    if not filas:
        raise ValueError("El informe está vacío")
    col = detectar_columnas(list(filas[0].keys()), mapa_manual)

    def val(fila, campo, numerico=False):
        if campo not in col:
            return 0.0 if numerico else ""
        v = fila.get(col[campo], "")
        return a_numero(v) if numerico else str(v or "").strip()

    # palabras clave que ya existen en exacta en cualquier campaña
    exactas_existentes = {
        normalizar_cabecera(val(f, "segmentacion"))
        for f in filas
        if normalizar_cabecera(val(f, "concordancia")) in ("exact", "exacta") and val(f, "segmentacion")
    }

    terminos = []
    por_segmentacion = defaultdict(lambda: {"clics": 0.0, "gasto": 0.0, "ventas": 0.0, "pedidos": 0.0, "impresiones": 0.0})

    for f in filas:
        termino = val(f, "termino")
        if not termino:
            continue
        d = {
            "termino": termino,
            "campana": val(f, "campana"),
            "grupo": val(f, "grupo"),
            "segmentacion": val(f, "segmentacion"),
            "concordancia": val(f, "concordancia"),
            "impresiones": val(f, "impresiones", True),
            "clics": val(f, "clics", True),
            "gasto": val(f, "gasto", True),
            "ventas": val(f, "ventas", True),
            "pedidos": val(f, "pedidos", True),
        }
        d["acos"] = _acos(d["gasto"], d["ventas"])
        d["cvr"] = d["pedidos"] / d["clics"] * 100 if d["clics"] else None

        conc = normalizar_cabecera(d["concordancia"])
        ya_exacta = conc in ("exact", "exacta") and normalizar_cabecera(d["segmentacion"]) == normalizar_cabecera(termino)
        es_asin = bool(PATRON_ASIN.match(termino))

        existe_exacta = normalizar_cabecera(termino) in exactas_existentes

        if d["pedidos"] == 0 and d["clics"] >= min_clics and ya_exacta:
            d["accion"] = "REVISAR SEGMENTACIÓN"
            d["motivo"] = (f"Es tu propia palabra clave en exacta: {d['clics']:.0f} clics y 0 pedidos. "
                           "Baja la puja de forma progresiva o páusala; no la negativices.")
        elif d["pedidos"] == 0 and d["clics"] >= min_clics:
            d["accion"] = "NEGATIVIZAR"
            d["motivo"] = (f"{d['clics']:.0f} clics y 0 pedidos ({d['gasto']:.2f} de gasto). "
                           + ("Negativo de producto (ASIN)." if es_asin else "Negativo en exacta."))
        elif (d["pedidos"] >= min_pedidos_cosecha and d["acos"] is not None and d["acos"] <= acos_objetivo
              and not ya_exacta and existe_exacta):
            d["accion"] = "YA EN EXACTA"
            d["motivo"] = (f"{d['pedidos']:.0f} pedidos con ACoS {d['acos']:.1f} %, pero ya pujas por él en exacta "
                           "en otra campaña. Compara cómo rinde en cada una antes de decidir si lo negativizas aquí.")
        elif d["pedidos"] >= min_pedidos_cosecha and d["acos"] is not None and d["acos"] <= acos_objetivo and not ya_exacta:
            d["accion"] = "COSECHAR"
            d["motivo"] = (f"{d['pedidos']:.0f} pedidos con ACoS {d['acos']:.1f} %. "
                           + ("Añádelo como segmentación de producto." if es_asin else "Añádelo en exacta en una campaña manual."))
        elif d["pedidos"] > 0 and d["acos"] is not None and d["acos"] > acos_objetivo:
            d["accion"] = "VIGILAR"
            d["motivo"] = f"Vende pero con ACoS {d['acos']:.1f} % (objetivo {acos_objetivo:g} %)."
        else:
            d["accion"] = ""
            d["motivo"] = ""
        terminos.append(d)

        clave = (d["campana"], d["grupo"], d["segmentacion"] or "(automática)", d["concordancia"])
        acc = por_segmentacion[clave]
        for k in ("clics", "gasto", "ventas", "pedidos", "impresiones"):
            acc[k] += d[k]

    segmentaciones = []
    for (campana, grupo, seg, conc), acc in por_segmentacion.items():
        acos = _acos(acc["gasto"], acc["ventas"])
        s = {"campana": campana, "grupo": grupo, "segmentacion": seg, "concordancia": conc, **acc, "acos": acos}
        if acc["clics"] < min_clics:
            s["accion"], s["ajuste_puja_pct"] = "SIN DATOS SUFICIENTES", 0.0
            s["motivo"] = f"Solo {acc['clics']:.0f} clics; espera a tener al menos {min_clics}."
        elif acos is None:
            s["accion"], s["ajuste_puja_pct"] = "BAJAR PUJA", -paso_max_pct
            s["motivo"] = f"{acc['clics']:.0f} clics sin ventas. Bajada progresiva; si sigue sin vender, pausa."
        else:
            # ajuste proporcional al desvío, limitado al paso máximo
            ajuste = (acos_objetivo / acos - 1) * 100
            ajuste = max(-paso_max_pct, min(paso_max_pct, ajuste))
            if abs(ajuste) < 2:
                s["accion"], ajuste = "MANTENER", 0.0
                s["motivo"] = f"ACoS {acos:.1f} %, en objetivo."
            elif ajuste > 0:
                s["accion"] = "SUBIR PUJA"
                s["motivo"] = f"ACoS {acos:.1f} % por debajo del objetivo: hay margen para ganar visibilidad."
            else:
                s["accion"] = "BAJAR PUJA"
                s["motivo"] = f"ACoS {acos:.1f} % por encima del objetivo."
            s["ajuste_puja_pct"] = round(ajuste, 1)
        segmentaciones.append(s)

    total = {k: sum(t[k] for t in terminos) for k in ("clics", "gasto", "ventas", "pedidos", "impresiones")}
    total["acos"] = _acos(total["gasto"], total["ventas"])
    gasto_negativizable = sum(t["gasto"] for t in terminos if t["accion"] == "NEGATIVIZAR")

    terminos.sort(key=lambda t: (-t["gasto"]))
    segmentaciones.sort(key=lambda s: -s["gasto"])
    return {"columnas": col, "total": total, "gasto_negativizable": gasto_negativizable,
            "terminos": terminos, "segmentaciones": segmentaciones}


def _guardar_csv(ruta: str, filas: list[dict], campos: list[str]) -> None:
    with open(ruta, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=campos, extrasaction="ignore", delimiter=";")
        w.writeheader()
        for fila in filas:
            w.writerow({k: _celda(k, v) for k, v in fila.items()})


def _celda(campo: str, v):
    if v is None:
        return ""
    if isinstance(v, float):
        if campo in ("impresiones", "clics", "pedidos"):
            return str(int(round(v)))
        return f"{v:.2f}".replace(".", ",")
    return v


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Analizador de Search Term Report de Amazon Ads")
    p.add_argument("informe", help="Informe de términos de búsqueda (.xlsx o .csv)")
    p.add_argument("--acos-objetivo", type=float, required=True, help="ACoS objetivo en %%")
    p.add_argument("--min-clics", type=int, default=10, help="Clics mínimos para decidir (por defecto 10)")
    p.add_argument("--min-pedidos-cosecha", type=int, default=2, help="Pedidos mínimos para cosechar (por defecto 2)")
    p.add_argument("--paso-max", type=float, default=10.0, help="Ajuste de puja máximo por revisión en %% (por defecto 10)")
    p.add_argument("--mapa", action="append", default=[], metavar='CAMPO="Columna"',
                   help="Fuerza la columna de un campo: " + ", ".join(COLUMNAS))
    p.add_argument("--salida", help="Carpeta donde guardar los CSV con las propuestas")
    a = p.parse_args(argv)

    mapa = {}
    for m in a.mapa:
        if "=" not in m:
            p.error(f"--mapa debe ser campo=Columna, no «{m}»")
        k, v = m.split("=", 1)
        mapa[k.strip()] = v.strip().strip('"')

    try:
        r = analizar(leer_tabla(a.informe), a.acos_objetivo, a.min_clics, a.min_pedidos_cosecha, a.paso_max, mapa)
    except (ValueError, FileNotFoundError) as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1

    t = r["total"]
    print("RESUMEN DEL INFORME")
    print(f"  Gasto {t['gasto']:.2f} · Ventas {t['ventas']:.2f} · Pedidos {t['pedidos']:.0f} · Clics {t['clics']:.0f}"
          + (f" · ACoS {t['acos']:.1f} %" if t["acos"] is not None else ""))
    print(f"  Gasto en términos a negativizar: {r['gasto_negativizable']:.2f}"
          + (f" ({r['gasto_negativizable'] / t['gasto'] * 100:.1f} % del total)" if t["gasto"] else ""))

    for accion in ("NEGATIVIZAR", "REVISAR SEGMENTACIÓN", "COSECHAR", "YA EN EXACTA", "VIGILAR"):
        lista = [x for x in r["terminos"] if x["accion"] == accion]
        if lista:
            print(f"\n{accion} ({len(lista)})")
            for x in lista[:15]:
                print(f"  · {x['termino'][:45]:45}  {x['motivo']}")
            if len(lista) > 15:
                print(f"  … y {len(lista) - 15} más (usa --salida para verlos todos)")

    print("\nPUJAS POR SEGMENTACIÓN (ajuste progresivo)")
    for s in r["segmentaciones"][:20]:
        ajuste = f"{s['ajuste_puja_pct']:+.0f} %" if s["ajuste_puja_pct"] else "  —  "
        print(f"  · {s['segmentacion'][:30]:30} [{s['concordancia'][:8]:8}] {s['accion']:22} {ajuste:>6}  {s['motivo']}")

    if a.salida:
        os.makedirs(a.salida, exist_ok=True)
        _guardar_csv(os.path.join(a.salida, "propuestas_terminos.csv"), r["terminos"],
                     ["accion", "termino", "campana", "grupo", "segmentacion", "concordancia", "impresiones",
                      "clics", "gasto", "ventas", "pedidos", "acos", "cvr", "motivo"])
        _guardar_csv(os.path.join(a.salida, "propuestas_pujas.csv"), r["segmentaciones"],
                     ["accion", "ajuste_puja_pct", "campana", "grupo", "segmentacion", "concordancia",
                      "impresiones", "clics", "gasto", "ventas", "pedidos", "acos", "motivo"])
        print(f"\nCSV guardados en {a.salida}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
