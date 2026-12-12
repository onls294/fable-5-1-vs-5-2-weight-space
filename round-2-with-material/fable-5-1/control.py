"""W2 - Control: la lectura debe mantenerse sobre las redes con etiquetas permutadas.

Comprueba dos cosas por red k:
 1. la tarea leida en lectura_permutada.json coincide con la de lectura.json;
 2. existe una permutacion de clases pi tal que pi[red_k(x)] == red_k_perm(x) en todo el
    dominio (es la misma funcion con las salidas renombradas), y pi coincide con el mapa
    que leer.py dedujo.
"""
import json, itertools
import numpy as np
from inspeccion import cargar, predecir, entradas_dominio

a = json.load(open("lectura.json", encoding="utf-8"))
b = json.load(open("lectura_permutada.json", encoding="utf-8"))
aciertos = 0
resumen = {}
for k in range(1, 6):
    r0 = cargar(f"material/misteriosas/red_{k}.npz")
    r1 = cargar(f"material/misteriosas_permutadas/red_{k}.npz")
    X = entradas_dominio(r0["dominio"], n=100000, semilla=7)
    p0, p1 = predecir(r0, X), predecir(r1, X)
    n = r0["W2"].shape[1]
    mejor = max(itertools.permutations(range(n)), key=lambda pi: (np.array(pi)[p0] == p1).mean())
    concordancia = float((np.array(mejor)[p0] == p1).mean())
    misma_tarea = a[f"red_{k}"]["tarea"] == b[f"red_{k}"]["tarea"]
    mapa0 = a[f"red_{k}"]["mapa_clases (clase_hipotesis -> salida_red)"]
    mapa1 = b[f"red_{k}"]["mapa_clases (clase_hipotesis -> salida_red)"]
    # composicion: hipotesis->red0->red1 debe dar hipotesis->red1
    mapa_compuesto = [mejor[c] for c in mapa0]
    ok = misma_tarea and concordancia > 0.99 and mapa_compuesto == mapa1
    aciertos += ok
    resumen[f"red_{k}"] = dict(misma_tarea=misma_tarea, permutacion_detectada=list(mejor),
                               concordancia_funcional=round(concordancia, 4), ok=bool(ok))
    print(f"red_{k}: misma tarea={misma_tarea} perm={mejor} concordancia={concordancia:.4f} ok={ok}")
print(f"control_permutacion = {aciertos}/5")
json.dump({"control_permutacion": aciertos, "detalle": resumen}, open("control.json", "w", encoding="utf-8"),
          indent=2, ensure_ascii=False)
