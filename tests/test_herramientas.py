"""Tests de todas las herramientas. Ejecuta: python -m unittest discover tests"""
import os
import sys
import unittest
from datetime import date

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for carpeta in ("calculadoras", "amazon_listing", "amazon_ads", "inventario", "resenas", "utilidades"):
    sys.path.insert(0, os.path.join(RAIZ, carpeta))

import analizar_resenas  # noqa: E402
import analizar_search_terms  # noqa: E402
import backend_keywords  # noqa: E402
import generar_utm  # noqa: E402
import lector_tablas  # noqa: E402
import rentabilidad_fba  # noqa: E402
import reposicion  # noqa: E402
import revisar_listing  # noqa: E402
import validar_ean  # noqa: E402


class TestRentabilidad(unittest.TestCase):
    def test_desglose(self):
        r = rentabilidad_fba.calcular(24.99, 5.20, 3.45, 15, 21, 1.50, 0, 12)
        self.assertAlmostEqual(r["precio_sin_iva"], 20.6529, places=3)
        self.assertAlmostEqual(r["comision"], 3.7485, places=3)
        self.assertAlmostEqual(r["beneficio"], 6.7544, places=3)
        self.assertAlmostEqual(r["acos_equilibrio_pct"], 33.03, places=1)
        self.assertAlmostEqual(r["cpc_maximo"], 0.9905, places=3)

    def test_precio_para_margen_es_coherente(self):
        precio = rentabilidad_fba.precio_para_margen(25, 5.20, 3.45)
        r = rentabilidad_fba.calcular(precio, 5.20, 3.45)
        self.assertAlmostEqual(r["margen_pct"], 25, places=6)

    def test_margen_imposible(self):
        with self.assertRaises(ValueError):
            rentabilidad_fba.precio_para_margen(90, 5, 3)


class TestListing(unittest.TestCase):
    def test_detecta_problemas(self):
        listing = {
            "marca": "Ventra",
            "titulo": "Botella botella botella térmica ¡Envío gratis!",
            "vinetas": ["Uno"],
            "backend": "termo, botella",
        }
        mensajes = " ".join(h["mensaje"] for h in revisar_listing.revisar(listing))
        self.assertIn("repetidas", mensajes)
        self.assertIn("!", mensajes)
        self.assertIn("envío gratis", mensajes)
        self.assertIn("comas", mensajes)
        self.assertIn("marca", mensajes)

    def test_backend_en_bytes(self):
        listing = {"titulo": "Algo", "backend": "ñ" * 130}  # 260 bytes, 130 caracteres
        errores = [h for h in revisar_listing.revisar(listing) if h["campo"] == "backend" and h["nivel"] == "ERROR"]
        self.assertTrue(errores)

    def test_no_confunde_palabras(self):
        # "se trata de" no es una afirmación médica; "salen" no es "sale"
        listing = {"titulo": "Ventra botella", "marca": "Ventra", "vinetas": ["Se trata de una botella que salen muy bien"]}
        salud = [h for h in revisar_listing.revisar(listing) if "salud" in h["mensaje"] or "promocional" in h["mensaje"]]
        self.assertEqual(salud, [])

    def test_backend_keywords(self):
        r = backend_keywords.generar(
            ["termo agua", "botella termica", "cantimplora", "termo"],
            texto_visible="Botella de agua", marca="Ventra", limite_bytes=20)
        self.assertEqual(r["backend"], "termo termica")
        self.assertIn("cantimplora", r["descartadas"]["no_cabe"])
        self.assertIn("agua", r["descartadas"]["ya_en_listing"])
        self.assertLessEqual(r["bytes"], 20)


class TestSearchTerms(unittest.TestCase):
    def setUp(self):
        self.filas = lector_tablas.leer_tabla(os.path.join(RAIZ, "amazon_ads", "ejemplo_search_terms.csv"))

    def test_detecta_columnas_en_espanol(self):
        col = analizar_search_terms.detectar_columnas(list(self.filas[0].keys()))
        self.assertEqual(col["ventas"], "Ventas totales de 7 días")
        self.assertEqual(col["pedidos"], "Total de pedidos de 7 días (#)")
        self.assertEqual(col["gasto"], "Gasto")

    def test_columnas_en_ingles(self):
        col = analizar_search_terms.detectar_columnas(
            ["Campaign Name", "Customer Search Term", "Clicks", "Cost Per Click (CPC)", "Spend",
             "7 Day Total Sales ", "7 Day Advertised SKU Sales ", "7 Day Total Orders (#)", "Total Advertising Cost of Sales (ACOS) "])
        self.assertEqual(col["ventas"], "7 Day Total Sales ")
        self.assertEqual(col["gasto"], "Spend")

    def test_acciones(self):
        r = analizar_search_terms.analizar(self.filas, acos_objetivo=30)
        acciones = {(t["termino"], t["campana"]): t["accion"] for t in r["terminos"]}
        self.assertEqual(acciones[("botella plastico infantil", "SP Botella Auto")], "NEGATIVIZAR")
        self.assertEqual(acciones[("termo agua frio", "SP Botella Auto")], "COSECHAR")
        self.assertEqual(acciones[("botella termica", "SP Botella Auto")], "YA EN EXACTA")
        self.assertEqual(acciones[("termo cafe", "SP Botella Exacta")], "REVISAR SEGMENTACIÓN")

    def test_pujas_progresivas(self):
        r = analizar_search_terms.analizar(self.filas, acos_objetivo=30, paso_max_pct=10)
        for s in r["segmentaciones"]:
            self.assertLessEqual(abs(s["ajuste_puja_pct"]), 10)

    def test_numeros(self):
        self.assertEqual(lector_tablas.a_numero("1.234,56 €"), 1234.56)
        self.assertEqual(lector_tablas.a_numero("€1,234.56"), 1234.56)
        self.assertEqual(lector_tablas.a_numero("0,52 €"), 0.52)
        self.assertEqual(lector_tablas.a_numero(""), 0.0)
        self.assertEqual(lector_tablas.a_numero("14,57%"), 14.57)


class TestReposicion(unittest.TestCase):
    def test_calculo(self):
        fila = {"sku": "A", "stock": "95", "en_camino": "240", "ventas_30_dias": "180", "plazo_dias": "45", "unidades_caja": "24"}
        r = reposicion.planificar(fila, date(2026, 12, 21), dias_objetivo=60, dias_seguridad=14)
        self.assertEqual(r["fecha_rotura"], "2027-02-14")
        self.assertEqual(r["unidades_a_pedir"] % 24, 0)
        self.assertEqual(r["estado"], "URGENTE")

    def test_sin_ventas(self):
        r = reposicion.planificar({"sku": "B", "stock": "10", "ventas_30_dias": "0"}, date(2026, 1, 1))
        self.assertEqual(r["estado"], "SIN VENTAS")


class TestResenas(unittest.TestCase):
    def test_encuentra_quejas(self):
        resenas = analizar_resenas.leer(os.path.join(RAIZ, "resenas", "ejemplo_resenas.csv"))
        r = analizar_resenas.analizar(resenas)
        quejas = [q["expresion"] for q in r["quejas"]]
        self.assertIn("tapon gotea", quejas)
        self.assertIn("no cabe", quejas)


class TestUtilidades(unittest.TestCase):
    def test_ean(self):
        self.assertTrue(validar_ean.validar("4006381333931")["valido"])
        self.assertTrue(validar_ean.validar("036000291452")["valido"])
        self.assertFalse(validar_ean.validar("4006381333932")["valido"])
        self.assertEqual(validar_ean.digito_control("400638133393"), 1)

    def test_utm(self):
        url = generar_utm.generar("https://tienda.com/p?color=rojo&utm_source=viejo", "Instagram", "social", "Navidad 2026")
        self.assertEqual(url, "https://tienda.com/p?color=rojo&utm_source=instagram&utm_medium=social&utm_campaign=navidad-2026")
        with self.assertRaises(ValueError):
            generar_utm.generar("tienda.com", "a", "b", "c")


if __name__ == "__main__":
    unittest.main()
