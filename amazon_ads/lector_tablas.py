"""
Lector de tablas sin dependencias: CSV y XLSX (primera hoja).

Amazon Ads descarga los informes en .xlsx o .csv. Para no obligar a instalar
pandas ni openpyxl, este módulo lee los dos formatos solo con la librería estándar.
"""
from __future__ import annotations

import csv
import io
import re
import unicodedata
import zipfile
import xml.etree.ElementTree as ET

NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
NS_REL = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"


def normalizar_cabecera(texto: str) -> str:
    texto = unicodedata.normalize("NFD", str(texto or "").lower())
    texto = "".join(c for c in texto if unicodedata.category(c) != "Mn")
    texto = re.sub(r"[^a-z0-9]+", " ", texto)
    return " ".join(texto.split())


def _columna_a_indice(ref: str) -> int:
    letras = re.match(r"[A-Z]+", ref).group(0)
    n = 0
    for c in letras:
        n = n * 26 + (ord(c) - 64)
    return n - 1


def leer_xlsx(ruta: str) -> list[dict]:
    with zipfile.ZipFile(ruta) as z:
        compartidas: list[str] = []
        if "xl/sharedStrings.xml" in z.namelist():
            raiz = ET.fromstring(z.read("xl/sharedStrings.xml"))
            for si in raiz.findall("m:si", NS):
                compartidas.append("".join(t.text or "" for t in si.iter(f"{{{NS['m']}}}t")))

        # localizar la primera hoja a través del workbook
        hoja = "xl/worksheets/sheet1.xml"
        try:
            wb = ET.fromstring(z.read("xl/workbook.xml"))
            rels = ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))
            primera = wb.find("m:sheets/m:sheet", NS)
            rid = primera.get(NS_REL)
            for r in rels:
                if r.get("Id") == rid:
                    destino = r.get("Target").lstrip("/")
                    hoja = destino if destino.startswith("xl/") else "xl/" + destino
        except (KeyError, AttributeError):
            pass

        raiz = ET.fromstring(z.read(hoja))
        filas: list[list] = []
        for fila in raiz.iter(f"{{{NS['m']}}}row"):
            valores: dict[int, object] = {}
            for celda in fila.findall("m:c", NS):
                idx = _columna_a_indice(celda.get("r"))
                tipo = celda.get("t")
                v = celda.find("m:v", NS)
                if tipo == "s" and v is not None:
                    valor = compartidas[int(v.text)]
                elif tipo == "inlineStr":
                    valor = "".join(t.text or "" for t in celda.iter(f"{{{NS['m']}}}t"))
                elif v is not None:
                    valor = v.text
                else:
                    valor = ""
                valores[idx] = valor
            if valores:
                filas.append([valores.get(i, "") for i in range(max(valores) + 1)])

    if not filas:
        return []
    cabecera = [str(c) for c in filas[0]]
    return [dict(zip(cabecera, f + [""] * (len(cabecera) - len(f)))) for f in filas[1:]]


def leer_csv(ruta: str) -> list[dict]:
    with open(ruta, "rb") as f:
        bruto = f.read()
    for codificacion in ("utf-8-sig", "cp1252", "latin-1"):
        try:
            texto = bruto.decode(codificacion)
            break
        except UnicodeDecodeError:
            continue
    muestra = texto[:5000]
    try:
        dialecto = csv.Sniffer().sniff(muestra, delimiters=",;\t")
    except csv.Error:
        dialecto = csv.excel
    return list(csv.DictReader(io.StringIO(texto), dialect=dialecto))


def leer_tabla(ruta: str) -> list[dict]:
    if ruta.lower().endswith((".xlsx", ".xlsm")):
        return leer_xlsx(ruta)
    return leer_csv(ruta)


def a_numero(valor) -> float:
    """Convierte '1.234,56 €', '€1,234.56', '12,5%' o '' en float."""
    if valor is None:
        return 0.0
    if isinstance(valor, (int, float)):
        return float(valor)
    s = re.sub(r"[^\d,.\-]", "", str(valor))
    if not s or s in "-.,":
        return 0.0
    if "," in s and "." in s:
        if s.rfind(",") > s.rfind("."):
            s = s.replace(".", "").replace(",", ".")
        else:
            s = s.replace(",", "")
    elif "," in s:
        if re.fullmatch(r"-?\d{1,3}(,\d{3}){2,}", s):
            s = s.replace(",", "")
        else:
            s = s.replace(",", ".")
    elif s.count(".") > 1:
        s = s.replace(".", "")
    try:
        return float(s)
    except ValueError:
        return 0.0
