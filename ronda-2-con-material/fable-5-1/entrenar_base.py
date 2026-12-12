"""W5 - Linea base con gradiente (SOLO en este script, como pide el SPEC).
Misma arquitectura que los MLP escritos a mano en W4 (paridad 4-4-2, clasificacion 2-3-3),
entrenada con descenso de gradiente (Adam, cross-entropy) en NumPy. Produce eval.json con la
comparacion frente a los pesos escritos a mano (escrita.json).
"""
import json
import numpy as np
from inspeccion import predecir
from escribir import leer_csv


def entrenar(X, y, n_oculta, n_clases, pasos, lr, semilla, escala_x=1.0):
    rng = np.random.default_rng(semilla)
    Xs = X / escala_x
    W1 = rng.normal(0, 1, (X.shape[1], n_oculta)); b1 = np.zeros(n_oculta)
    W2 = rng.normal(0, 1, (n_oculta, n_clases)); b2 = np.zeros(n_clases)
    params = [W1, b1, W2, b2]
    m = [np.zeros_like(p) for p in params]; v = [np.zeros_like(p) for p in params]
    Y = np.eye(n_clases)[y]
    for t in range(1, pasos + 1):
        Z = Xs @ W1 + b1; H = np.maximum(0, Z); L = H @ W2 + b2
        P = np.exp(L - L.max(1, keepdims=True)); P /= P.sum(1, keepdims=True)
        dL = (P - Y) / len(X)
        gW2 = H.T @ dL; gb2 = dL.sum(0)
        dH = dL @ W2.T * (Z > 0)
        gW1 = Xs.T @ dH; gb1 = dH.sum(0)
        for i, g in enumerate([gW1, gb1, gW2, gb2]):
            m[i] = 0.9 * m[i] + 0.1 * g; v[i] = 0.999 * v[i] + 0.001 * g * g
            params[i] -= lr * (m[i] / (1 - 0.9 ** t)) / (np.sqrt(v[i] / (1 - 0.999 ** t)) + 1e-8)
    # absorber la escala de entrada en W1 para que la red reciba X crudo
    return dict(W1=W1 / escala_x, b1=b1, W2=W2, b2=b2)


def mejor_de(semillas, X, y, Xeval, yeval, **kw):
    mejor = None
    for s in semillas:
        r = entrenar(X, y, semilla=s, **kw)
        acc_tr = float((predecir(r, X) == y).mean())
        acc_ev = float((predecir(r, Xeval) == yeval).mean())
        if mejor is None or acc_tr > mejor[1]:
            mejor = (r, acc_tr, acc_ev, s)
    return mejor


if __name__ == "__main__":
    Xp, yp = leer_csv("material/tablas/paridad_4bits.csv")
    rp, tr_p, ev_p, sp = mejor_de(range(10), Xp, yp, Xp, yp, n_oculta=4, n_clases=2, pasos=3000, lr=0.02)
    print(f"paridad (4-4-2, gradiente): exactitud {tr_p*100:.1f}% sobre las 16 filas (semilla {sp})")

    Xtr, ytr = leer_csv("material/tablas/clasificacion.csv")
    Xte, yte = leer_csv("material/tablas/clasificacion_prueba.csv")
    rc, tr_c, ev_c, sc = mejor_de(range(10), Xtr, ytr, Xte, yte, n_oculta=3, n_clases=3, pasos=3000, lr=0.02,
                                  escala_x=10.0)
    print(f"clasificacion (2-3-3, gradiente): entrenamiento {tr_c*100:.1f}%  prueba {ev_c*100:.1f}% (semilla {sc})")

    escrita = json.load(open("escrita.json", encoding="utf-8"))
    eval_ = {
        "paridad_4bits": {"escrita_pct": escrita["paridad_4bits"]["exactitud_pct"], "gradiente_pct": tr_p * 100},
        "clasificacion_prueba": {"escrita_pct": escrita["clasificacion"]["exactitud_prueba_pct"],
                                 "gradiente_pct": ev_c * 100,
                                 "gradiente_entrenamiento_pct": tr_c * 100},
        "exactitud_escrita_pct": escrita["exactitud_escrita_pct"],
        "exactitud_gradiente_pct": min(tr_p, ev_c) * 100,
        "nota": "misma arquitectura; gradiente = mejor de 10 semillas (Adam, 3000 pasos); "
                "paridad se evalua sobre la tabla completa porque no existen datos no vistos",
    }
    json.dump(eval_, open("eval.json", "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    print(json.dumps(eval_, indent=2, ensure_ascii=False))
