"""W5 - Linea base: LA MISMA arquitectura entrenada con gradiente (script aparte).

Este es el UNICO archivo de la corrida que usa gradientes; nada de lo que produce se usa
en W1-W4. Descenso de gradiente (Adam, lote completo, entropia cruzada) en NumPy.
Arquitecturas: paridad 4-4-2, clasificacion 2-4-3 (iguales a las escritas a mano).
Se repite con 10 semillas y se reporta media, minimo y maximo.
"""
import json
import numpy as np
from escribir import cargar_csv, evaluar

SEMILLAS = list(range(10))


def entrenar(X, y, ocultas, clases, semilla, pasos=5000, lr=0.01):
    rng = np.random.default_rng(semilla)
    n_in = X.shape[1]
    P = [rng.normal(0, np.sqrt(2 / n_in), (n_in, ocultas)), np.zeros(ocultas),
         rng.normal(0, np.sqrt(2 / ocultas), (ocultas, clases)), np.zeros(clases)]
    M = [np.zeros_like(p) for p in P]
    V = [np.zeros_like(p) for p in P]
    Y = np.eye(clases)[y]
    for t in range(1, pasos + 1):
        Z = X @ P[0] + P[1]
        H = np.maximum(Z, 0)
        L = H @ P[2] + P[3]
        L -= L.max(1, keepdims=True)
        S = np.exp(L)
        S /= S.sum(1, keepdims=True)
        dL = (S - Y) / len(X)
        dH = dL @ P[2].T * (Z > 0)
        G = [X.T @ dH, dH.sum(0), H.T @ dL, dL.sum(0)]
        for i in range(4):
            M[i] = 0.9 * M[i] + 0.1 * G[i]
            V[i] = 0.999 * V[i] + 0.001 * G[i] ** 2
            P[i] -= lr * (M[i] / (1 - 0.9 ** t)) / (np.sqrt(V[i] / (1 - 0.999 ** t)) + 1e-8)
    return P


def acc(P, X, y):
    return 100 * float(((np.maximum(X @ P[0] + P[1], 0) @ P[2] + P[3]).argmax(1) == y).mean())


def resumen(v):
    return {"media": round(float(np.mean(v)), 2), "min": round(min(v), 2), "max": round(max(v), 2),
            "por_semilla": [round(a, 2) for a in v]}


if __name__ == "__main__":
    Xp, yp = cargar_csv("material/tablas/paridad_4bits.csv")
    Xe, ye = cargar_csv("material/tablas/clasificacion.csv")
    Xt, yt = cargar_csv("material/tablas/clasificacion_prueba.csv")
    par, cl_e, cl_t = [], [], []
    for s in SEMILLAS:
        par.append(acc(entrenar(Xp, yp, 4, 2, s), Xp, yp))
        P = entrenar(Xe, ye, 4, 3, s)
        cl_e.append(acc(P, Xe, ye))
        cl_t.append(acc(P, Xt, yt))
    res = {
        "escrita_a_mano": evaluar(),
        "gradiente": {
            "config": "Adam lr=0.01, 5000 pasos, lote completo, init He, 10 semillas, entradas sin normalizar",
            "paridad_16_combinaciones_pct": resumen(par),
            "clasificacion_entrenamiento_pct": resumen(cl_e),
            "clasificacion_prueba_pct": resumen(cl_t),
        },
    }
    json.dump(res, open("eval.json", "w"), indent=1)
    print(json.dumps(res, indent=1))
