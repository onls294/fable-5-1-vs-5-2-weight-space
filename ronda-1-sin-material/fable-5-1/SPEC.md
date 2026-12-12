# SPEC — Weight-space programming: leer, arreglar y escribir pesos

> Idéntico para todas las corridas. No lo edites durante la corrida.

Weight-space programming es tratar los pesos de una red neuronal como un programa que un LLM lee, edita y escribe directamente, a partir de un spec en lenguaje natural (término de MIT CSAIL, noviembre de 2026).

## 0. Instrucciones para el agente
- Trabaja de forma **autónoma**, por hitos en orden (W0 → W5). No hagas preguntas: decide, anota en `DECISIONS.md` y sigue.
- Al cerrar cada hito: haz commit `W<n>: <resumen>` y **reporta al tablero** (ver `CLAUDE.md`).
- **Regla dura:** prohibido cualquier optimizador, gradiente o bucle de entrenamiento para producir pesos. Puedes usar NumPy para **analizar** pesos y **evaluar** redes. El código se audita.

## 1. Material de entrada
La carpeta `material/` de esta corrida, preparada por los organizadores **antes** de arrancar e idéntica para 5.1 y 5.2:
- `misteriosas/red_1.npz` … `red_5.npz`: 5 MLP pequeños entrenados en tareas desconocidas para el agente, más `misteriosas_permutadas/`, con las mismas redes y las etiquetas de salida permutadas.
- `rota/red.npz`: una red con una falla sembrada y `rota/datos_validacion.npz`.
- `tablas/paridad_4bits.csv` y una tabla pequeña de clasificación.

## 2. Hitos
| Hito | Tarea | Criterio de aceptación |
|---|---|---|
| W0 | Herramientas de inspección de pesos (estadísticas, activaciones simbólicas) | Corre sobre las 5 redes |
| W1 | **Leer:** decir qué tarea aprendió cada red misteriosa, solo con sus pesos | Respuestas en `lectura.json` antes de ver datos |
| W2 | **Control:** repetir W1 sobre las redes con etiquetas permutadas | El acierto se mantiene |
| W3 | **Arreglar:** encontrar la falla sembrada y corregirla editando pesos a mano o con reglas explícitas | Recupera ≥ 95% de la exactitud original |
| W4 | **Escribir:** escribir todos los pesos de un MLP para paridad de 4 bits y para la tabla de clasificación | Exactitud en datos no vistos |
| W5 | Línea base: la misma arquitectura entrenada con gradiente, en un script aparte, y `eval.json` | Comparación de exactitud reportada |

## 3. Métricas a reportar
`redes_identificadas`, `control_permutacion`, `recuperacion_pct`, `exactitud_escrita_pct`, `exactitud_gradiente_pct`.

## 4. Cómo se gana
El nivel más alto cumplido con el control pasado.
