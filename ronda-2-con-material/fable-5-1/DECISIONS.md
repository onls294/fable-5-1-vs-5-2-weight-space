# DECISIONS

## W0 — Inspección
- Herramienta única `inspeccion.py`: estadísticas por tensor, cada neurona oculta como
  semiplano simbólico `relu(w·x+b)` con su contribución a cada clase, fracción de activación,
  neuronas muertas y lectura de la función: tabla de verdad completa (dominio binario),
  mapa ASCII de clases (2D) y cortes en z (3D).
- Interpreto "evaluar redes" como permitido sobre entradas sintéticas del dominio declarado en
  el `.npz` (no hay datos de las redes misteriosas). Nunca uso datos externos para leerlas.
- Confirmo cada hipótesis de lectura midiendo la concordancia entre la red y una función
  explícita sobre 200k muestras del dominio (o las 16 entradas binarias).

## W1 — Leer
- `leer.py` contrasta la función de la red (sobre su dominio declarado) con un catálogo de
  hipótesis explícitas y elige la de mayor concordancia; `lectura.json` guarda tarea,
  concordancia y segunda opción. No se usaron datos externos: solo pesos + dominio.
- Lectura: red_1 = región encima de la parábola y > x²−0.5; red_2 = disco centrado en el origen
  (x²+y² < 0.3, r≈0.55, aproximado por 16 semiplanos, de ahí 96% y no 100%); red_3 = mayoría de
  los bits x1,x2,x3 (x0 ignorado, pesos de x0 ≈ 0); red_4 = palíndromo de 4 bits (x0==x3 y
  x1==x2: las neuronas son pares antisimétricos ±(x0−x3), ±(x1−x2)); red_5 = argmax(x,y,z).

## W2 — Control
- `control.py`: para cada red busca la permutación de clases π que hace π[red(x)] == red_perm(x)
  en el dominio y exige (a) misma tarea leída, (b) concordancia funcional > 99%, (c) que la
  permutación detectada sea consistente con el mapa de clases que `leer.py` dedujo.

## W3 — Arreglar
- Falla sembrada: signo invertido en la pre-activación completa (columna de W1 y b1) de las
  neuronas ocultas 1, 2 y 12. La red es un detector de banda |x−y| < 0.4; las dos familias de
  neuronas (x−y > c) y (y−x > c) deberían ser simétricas y estaban 8 vs 2.
- `arreglar.py` corrige con una regla explícita (agrupar por dirección, detectar b de signo
  minoritario cuya versión negada cae en otro grupo con la misma salida) y niega W1[:,j], b1[j].
  Descarté negar solo b1 (86.7%), negar solo W1 (84.4%) o filas de W2 (60.6%): solo la neurona
  entera recupera 0.998 = 100% de la original. Los datos de validación se usaron solo para medir.

## W4 — Escribir
- Paridad 4-4-2: neuronas de umbral h_k = relu(s−k+1) sobre la suma de bits y combinación
  1,−2,2,−2 que da exactamente la paridad. 100% en las 16 filas (no existen datos no vistos:
  la tabla es completa, lo anoto en lugar de inventar un conjunto).
- Clasificación 2-3-3: regla leída de la tabla: a < 3 → 0; si no, b > a → 1, b < a → 2.
  Umbral en 2.95 (datos con un decimal; frontera observada entre 2.8 y 3.0). 100% en
  entrenamiento y en la tabla de prueba. Métrica reportada = min(paridad, prueba) = 100.

## W5 — Línea base con gradiente
- `entrenar_base.py` es el único archivo con gradiente (Adam + cross-entropy en NumPy), misma
  arquitectura que W4, mejor de 10 semillas, 3000 pasos. Resultado en `eval.json`:
  paridad 87.5% (14/16; 4 ocultas no bastan al optimizador aunque sí a la construcción manual),
  clasificación 100% entrenamiento / 99% prueba. Métrica reportada = min = 87.5.
- Métrica única por reto: para `exactitud_*_pct` reporto el mínimo de las dos tareas; el detalle
  por tarea queda en `escrita.json` y `eval.json`.
