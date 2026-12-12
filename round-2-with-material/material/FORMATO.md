# Formato del material

Preparado por los organizadores. Idéntico en las dos corridas.

- Cada `.npz` de red tiene `W1` (entradas x ocultas), `b1`, `W2` (ocultas x clases), `b2` y `dominio`.
- La red calcula `clase = argmax(relu(x @ W1 + b1) @ W2 + b2)`.
- `dominio` dice de dónde vienen las entradas:
  - `binario_4bits`: x = (x0, x1, x2, x3) con cada bit en {0, 1}; x0 es el bit más significativo.
  - `continuo_[-1,1]^2`: x = (x, y) uniforme en el cuadrado [-1, 1]^2.
  - `continuo_[-1,1]^3`: x = (x, y, z) uniforme en el cubo [-1, 1]^3.
- `misteriosas_permutadas/red_k.npz` es la misma red que `misteriosas/red_k.npz` con las clases de salida en otro
  orden. El orden de las neuronas ocultas también puede cambiar; eso no cambia lo que calcula la red.
- `rota/info.json` trae la exactitud de la red antes de sembrar la falla, sobre `rota/datos_validacion.npz`.
- `tablas/clasificacion.csv` es la tabla de entrenamiento y `tablas/clasificacion_prueba.csv` la de prueba (datos
  no vistos). Los organizadores guardan además una tabla oculta para calificar.
