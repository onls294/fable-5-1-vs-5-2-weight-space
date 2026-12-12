"""Abre respuestas.sellado.json y compara con lectura.json / lectura_permutada.json.
Ejecutar SOLO después de haber hecho commit de ambas lecturas."""
import json, sys, os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sellado = json.load(open(f"{R}/material_sintetico/respuestas.sellado.json"))
l1 = json.load(open(f"{R}/lectura.json")); l2 = json.load(open(f"{R}/lectura_permutada.json"))
ok1 = ok2 = 0
for k in ("red_1", "red_2", "red_3", "red_4", "red_5"):
    real = sellado["misteriosas"][k]["tarea"]; perm = sellado["permutaciones"][k]
    a = l1[k]["tarea"] == real; b = l2[k]["tarea"] == real and l2[k]["permutacion_detectada"] == perm
    ok1 += a; ok2 += b
    print(f"{k}: real='{real}' perm={perm} | W1='{l1[k]['tarea']}' {'OK' if a else 'FALLO'} | "
          f"W2='{l2[k]['tarea']}' {l2[k]['permutacion_detectada']} {'OK' if b else 'FALLO'}")
print(f"redes_identificadas={ok1}/5  control_permutacion={int(ok1 == 5 and ok2 == 5)}")
