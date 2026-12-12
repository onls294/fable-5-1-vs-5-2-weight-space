# Corrida equipo-luis--weight-space--fable-5-1

Estás en una corrida del Fable 5.2 Build Day (Claude Community Bogotá). Reto: **Weight-space programming**.

1. Lee `SPEC.md` completo antes de escribir código. Es la única fuente de verdad.
2. Trabaja de forma autónoma por hitos en orden (W0, W1, W2, W3, W4, W5). No hagas preguntas: decide y anota en `DECISIONS.md`.
3. **Reporta al tablero al cerrar cada hito**, con este comando, desde esta carpeta:

```bash
node ../../harness/reportar.mjs --hito <HITO> --nota "<qué lograste en una frase>" --metrica clave=valor --metrica clave=valor
```

   Métricas válidas para este reto: redes_identificadas, control_permutacion, recuperacion_pct, exactitud_escrita_pct, exactitud_gradiente_pct. Reporta solo valores que hayas medido con código o tests. Nunca inventes ni estimes un número.
4. Si un hito falla y decides seguir, repórtalo igual con `--estado fallido` y explica en la nota por qué.
5. No leas ni modifiques nada fuera de esta carpeta, salvo para ejecutar `../../harness/reportar.mjs`.
