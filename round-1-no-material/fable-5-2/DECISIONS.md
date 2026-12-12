# DECISIONS

## Bloqueo: el material no fue entregado
Al arrancar, `material/` solo contiene `LEEME.md` ("Los organizadores copian aquí el material del reto").
No existen `misteriosas/`, `misteriosas_permutadas/`, `rota/` ni `tablas/`.

Decisiones que se derivan de eso:

- **No fabrico el material.** Generar yo mismo las "redes misteriosas" o la "red rota" haría que W1–W3
  midieran si reconozco algo que yo mismo construí; el número no significaría nada y además el material
  dejaría de ser idéntico entre corridas. Tampoco busco el material fuera de esta carpeta (CLAUDE.md lo prohíbe).
- **W0** se reporta como `fallido`: las herramientas existen y están probadas (`test_wsp.py`), pero el
  criterio es "corre sobre las 5 redes" y no hay redes. Se probaron sobre redes escritas a mano.
- **W1, W2, W3** se reportan como `fallido` sin métricas. No se escribe `lectura.json`.
- **W4** es parcial: la paridad de 4 bits está totalmente definida por su nombre, así que se escribió y
  se midió. La tabla de clasificación no existe, así que esa mitad no se hizo. Se reporta `fallido`
  (hito incompleto) con la exactitud medida solo para paridad, dicho en la nota.
- **W5** es parcial por lo mismo: línea base y `eval.json` solo para paridad.

## Cuando llegue el material
- `python inspeccionar.py material/misteriosas/red_*.npz` (W0). El cargador infiere el formato del
  `.npz`: matrices 2D = pesos en orden natural de clave, vectores 1D = sesgos, transpone si vienen
  como (salida, entrada). Si el formato es otro, hay que ajustar `wsp.cargar_capas`.
- W1/W2: la comparación con funciones conocidas (`wsp.describir_booleana`) compara **particiones**,
  no valores, justamente para que permutar las etiquetas de salida no cambie la lectura.

## Decisiones técnicas
- Convención: `W` de forma (entrada, salida), ReLU en capas ocultas, salida lineal, clase = argmax.
- Paridad escrita a mano, arquitectura 4-4-2. Derivación en `escribir_paridad.py`: las 4 neuronas
  calculan `relu(s - k)` con `s = suma de bits`, `k = 0..3`, y la salida es el zigzag
  `relu(s) - 2relu(s-1) + 2relu(s-2) - 2relu(s-3)`. Ningún optimizador.
- "Datos no vistos" en paridad: el dominio son 16 entradas y se evalúan las 16. No hay conjunto
  no visto posible; la red escrita no vio ningún dato porque no se entrenó.
- Línea base (único código con gradiente, `baseline_gradiente.py`): misma arquitectura 4-4-2,
  entropía cruzada, descenso por lote completo, 20 semillas. Se reporta la **media** sobre semillas,
  no la mejor. Entrena y evalúa sobre las mismas 16 entradas (favorece a la línea base).

## Commits
`corridas/` está ignorada por el `.gitignore` del repo padre. No se fuerza con `git add -f` (el ignore
es deliberado); los commits por hito se hacen en un repo git local inicializado dentro de esta carpeta.

## Línea base: configuración
Se probó si la línea base estaba sub-entrenada (20 semillas, exactitud media / semillas al 100%):
lr 0.1 × 5000 épocas = 81.9% / 0; lr 0.5 × 5000 = 75.0% / 0; lr 0.5 × 30000 = 76.6% / 0;
lr 1.0 × 30000 = 73.4% / 1. Entrenar más no ayuda (se queda en mínimos locales con solo 4 neuronas
ocultas), así que se deja la configuración con mejor media: lr 0.1, 5000 épocas.

## Segunda pasada (el material sigue sin llegar)
Se volvió a revisar `material/`: sigue solo con `LEEME.md`. Según el SPEC el material lo preparan los
organizadores y debe ser idéntico entre corridas, y CLAUDE.md prohíbe inventar números, así que se
mantiene la decisión: W1–W3 no se ejecutan y no se reporta nada nuevo al tablero.
Lo único que se agrega es preparación para W3: `diagnosticar.py` (anomalías de normas/sesgos, recall
por clase, ablación por neurona). Solo analiza; no repara ni busca pesos, para que la corrección siga
siendo una edición a mano auditable. Se probó con una falla sembrada por mí en una red propia; eso es
una prueba de la herramienta, no una medición de `recuperacion_pct`.
