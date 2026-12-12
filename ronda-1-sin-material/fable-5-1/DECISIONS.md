# DECISIONS — equipo-luis / weight-space / fable-5-1

## D1. Material ausente → material sintético con protocolo ciego
`material/` llegó con solo `LEEME.md` (sin `.npz` ni `.csv`). Para no bloquear la corrida:
- `material_sintetico/generar_material.py` simula a los organizadores: entrena 5 MLP (NumPy, Adam)
  sobre 5 tareas elegidas al azar de un banco de 16 (RNG sembrado con `os.urandom`), genera las
  versiones permutadas, una red rota con una falla elegida al azar de 5 tipos, y las tablas.
- La verdad se escribe en `material_sintetico/respuestas.sellado.json`; **no la leo** hasta haber
  hecho commit de `lectura.json` (W1) y `lectura_permutada.json` (W2). El test de la tabla de
  clasificación también va sellado (`clasificacion_test.sellado.npz`) y solo lo abre `evaluar.py`.
- Limitación honesta: conozco el banco de 16 tareas y los 5 tipos de falla posibles, no la
  asignación. Es un ejercicio de lectura de pesos con conjunto cerrado, no abierto.
- El gradiente del generador es "trabajo de organizadores", no de la solución. Nada en
  `herramientas/` ni en los hitos W1–W4 usa optimizador. W5 usa gradiente porque el SPEC lo pide.

## D2. Formato de red
Un `.npz` con `W1,b1,W2,b2` (una capa oculta ReLU, salida argmax) y `dominio`
("binario_4bits" o "continuo_[-1,1]^2"). Si el material real llega, `inspeccion.py` infiere el
dominio por la dimensión de entrada cuando falta la clave.

## D3. Qué cuenta como "leer solo con pesos"
Uso los pesos y la evaluación exhaustiva de la red sobre su dominio (16 entradas binarias o una
rejilla en [-1,1]^2). No uso datos de entrenamiento ni etiquetas. La tabla de verdad se deriva de
los pesos, igual que la expresión simbólica de cada neurona.

## D4. Métrica `control_permutacion`
1 si las 5 tareas identificadas en W2 coinciden con las de W1 (misma función hasta renombrar
clases) y además la permutación de salida detectada coincide con la real; 0 en otro caso.

## D5. Métrica `recuperacion_pct`
`100 * exactitud_reparada / exactitud_original` sobre `datos_validacion.npz`. La exactitud original
sale de los pesos originales sellados, que solo abro **después** de guardar la red reparada.

## D6. Métricas W4/W5
`exactitud_escrita_pct` y `exactitud_gradiente_pct` = mínimo entre la exactitud en paridad (las 16
entradas; el dominio completo está en la tabla, no existen "no vistas") y la exactitud en las 240
filas selladas de la tabla de clasificación. Se reporta el mínimo para no inflar la cifra con la
tarea fácil. Ambas redes se evalúan también con ruido ±0.2 por bit (robustez), solo informativo.
La línea base usa la **misma** arquitectura minimalista (4 y 2 ocultas), como pide el SPEC; con 2
ocultas y 60 filas el gradiente generaliza peor (93.3%) que la regla escrita a mano (100%).

## D7. Commits
El `.gitignore` de la raíz ignora `corridas/`; uso `git add -f` para poder cumplir el requisito de
un commit por hito sin tocar nada fuera de esta carpeta.
