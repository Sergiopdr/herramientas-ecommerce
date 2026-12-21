# Cómo contribuir

¡Gracias por querer mejorar estas herramientas! Cualquier ayuda vale: corregir un error, mejorar un texto, añadir una herramienta o simplemente contar qué echas en falta.

## Reglas del proyecto

1. **Sin dependencias externas.** Todo funciona con la librería estándar de Python 3.10+. Así cualquiera puede usarlo sin instalar nada.
2. **Una herramienta, un archivo ejecutable**, con `--help` y una explicación al principio del archivo (qué hace, supuestos y ejemplos de uso).
3. **Datos de ejemplo** en la misma carpeta, inventados. Nunca subas informes reales de una cuenta ni datos de clientes.
4. **Tests** en `tests/` para cada cálculo. Ejecuta `python -m unittest discover tests` antes de abrir el *pull request*.
5. **Nada se conecta a Amazon** ni a ningún servicio: las herramientas leen ficheros que descarga el usuario.
6. Textos en español claro. Las cifras con supuestos se explican.

## Pasos

1. Haz un *fork* del repositorio y crea una rama: `git checkout -b mi-mejora`
2. Haz tus cambios y añade tests.
3. `python -m unittest discover tests`
4. Abre un *pull request* explicando qué cambia y por qué.

## ¿Has encontrado un error?

Abre un *issue* con el comando que ejecutaste, lo que esperabas y lo que pasó. Si es un problema leyendo un informe, indica el marketplace, el idioma y las cabeceras de las columnas (sin datos reales).
