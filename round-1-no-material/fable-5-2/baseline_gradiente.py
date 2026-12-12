"""W5 - Linea base CON gradiente (script aparte; unico lugar donde se entrena).

Misma arquitectura que la red escrita a mano (4-4-2, ReLU, argmax), entrenada con
descenso de gradiente por lote completo y entropia cruzada, en NumPy puro.
Los pesos que salen de aqui NO se usan en ningun otro hito. Escribe eval.json.
"""
import itertools
import json

import numpy as np

import wsp
from escribir_paridad import pesos_paridad

SEMILLAS = range(20)
EPOCAS = 5000
LR = 0.1


def entrenar(X, y, semilla, oculto=4):
    rng = np.random.default_rng(semilla)
    W1 = rng.normal(0, np.sqrt(2 / X.shape[1]), (X.shape[1], oculto)); b1 = np.zeros(oculto)
    W2 = rng.normal(0, np.sqrt(2 / oculto), (oculto, 2)); b2 = np.zeros(2)
    Y = np.eye(2)[y]
    for _ in range(EPOCAS):
        h = np.maximum(X @ W1 + b1, 0)
        z = h @ W2 + b2
        p = np.exp(z - z.max(axis=1, keepdims=True)); p /= p.sum(axis=1, keepdims=True)
        dz = (p - Y) / len(X)
        dh = (dz @ W2.T) * (h > 0)
        W2 -= LR * h.T @ dz; b2 -= LR * dz.sum(0)
        W1 -= LR * X.T @ dh; b1 -= LR * dh.sum(0)
    return [(W1, b1), (W2, b2)]


if __name__ == "__main__":
    X = np.array(list(itertools.product([0, 1], repeat=4)), dtype=float)
    y = X.sum(axis=1).astype(int) % 2
    accs = [wsp.exactitud(entrenar(X, y, s), X, y) for s in SEMILLAS]
    escrita = wsp.exactitud(pesos_paridad(), X, y)
    res = {
        "tarea": "paridad_4bits",
        "arquitectura": "4-4-2 ReLU",
        "evaluacion": "las 16 entradas posibles (dominio completo; el gradiente entrena sobre las mismas 16)",
        "escrita_a_mano": {"exactitud_pct": 100 * escrita},
        "gradiente": {
            "semillas": len(accs), "epocas": EPOCAS, "lr": LR,
            "exactitud_media_pct": 100 * float(np.mean(accs)),
            "exactitud_min_pct": 100 * min(accs), "exactitud_max_pct": 100 * max(accs),
            "semillas_al_100": int(sum(a == 1.0 for a in accs)),
            "por_semilla_pct": [100 * a for a in accs],
        },
        "tabla_clasificacion": "NO EVALUADA: material/tablas/ no fue entregado",
    }
    with open("eval.json", "w", encoding="utf-8") as f:
        json.dump(res, f, indent=2, ensure_ascii=False)
    print(json.dumps(res, indent=2, ensure_ascii=False))
