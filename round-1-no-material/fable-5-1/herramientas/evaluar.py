"""Evalúa redes (escritas a mano o entrenadas) en paridad y en la tabla de clasificación.
Uso: python herramientas/evaluar.py <carpeta_con_paridad.npz_y_clasificacion.npz>
Datos no vistos:
  - paridad: el dominio completo son 16 entradas (todas en la tabla); se evalúan las 16 y
    además 2000 entradas con ruido uniforme ±0.2 por bit (robustez fuera de la tabla).
  - clasificación: tablas/clasificacion.csv (60 filas, visibles) y
    tablas/clasificacion_test.sellado.npz (240 filas nunca vistas al escribir los pesos).
"""
import sys, os, json
import numpy as np

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def predecir(red, X):
    return np.argmax(np.maximum(X @ red["W1"] + red["b1"], 0) @ red["W2"] + red["b2"], 1)

def evaluar(carpeta):
    out = {}
    p = np.load(f"{carpeta}/paridad.npz")
    X = np.array([[(i >> (3 - j)) & 1 for j in range(4)] for i in range(16)], float)
    y = X.sum(1).astype(int) % 2
    out["paridad_16_entradas"] = float((predecir(p, X) == y).mean())
    rng = np.random.default_rng(0)
    Xr = np.repeat(X, 125, 0); Xr = Xr + rng.uniform(-0.2, 0.2, Xr.shape); yr = np.repeat(y, 125)
    out["paridad_ruido_0.2"] = float((predecir(p, Xr) == yr).mean())

    c = np.load(f"{carpeta}/clasificacion.npz")
    D = np.genfromtxt(f"{R}/material_sintetico/tablas/clasificacion.csv", delimiter=",", skip_header=1)
    out["clasificacion_tabla_visible"] = float((predecir(c, D[:, :2]) == D[:, 2].astype(int)).mean())
    t = np.load(f"{R}/material_sintetico/tablas/clasificacion_test.sellado.npz")
    out["clasificacion_test_no_visto"] = float((predecir(c, t["X"]) == t["y"]).mean())
    return out

if __name__ == "__main__":
    carpeta = sys.argv[1] if len(sys.argv) > 1 else f"{R}/escritas"
    res = evaluar(carpeta)
    print(json.dumps(res, indent=1))
    json.dump(res, open(f"{carpeta}/eval.json", "w"), indent=1)
