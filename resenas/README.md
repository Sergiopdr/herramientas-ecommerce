# Analizador de reseñas

Descubre de qué se quejan los clientes y qué valoran, comparando las expresiones que más se repiten en las reseñas negativas frente a las positivas.

```bash
python analizar_resenas.py ejemplo_resenas.csv
python analizar_resenas.py resenas_competencia.csv --negativas-hasta 3 --top 20
```

CSV con una columna de puntuación (`puntuacion`, `rating`, `estrellas`…) y otra de texto (`texto`, `comentario`, `review`…). El título es opcional.

Ejemplo de salida:

```
DE QUÉ SE QUEJAN (más frecuente en negativas que en positivas)
  · tapon gotea                    3 reseñas (50 % de las negativas)
      «Gotea El tapón gotea si la llevas tumbada en la mochila. Me mojó el portátil.»
  · pintura se descascarilla       2 reseñas (33 % de las negativas)
  · no cabe                        2 reseñas (33 % de las negativas)
```

Para qué usarlo:

- **Antes de lanzar:** analiza las reseñas de los 5-10 competidores principales. Las quejas que se repiten en varios vendedores son defectos de la categoría: si tu producto los resuelve, ese es tu mensaje principal.
- **Con tu producto:** prioriza mejoras de producto, de packaging o de las instrucciones.
- **Para el listing:** lo que más valoran los clientes va en el título, la primera viñeta y las imágenes.

Las reseñas tienes que aportarlas tú (exportadas o copiadas). Con menos de 50 reseñas, los porcentajes son orientativos.
