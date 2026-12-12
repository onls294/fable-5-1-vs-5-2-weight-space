"""
W5 — Línea base con gradiente (script APARTE, es el único lugar de la solución que entrena).
Misma arquitectura que las redes escritas a mano: paridad 4->4->2, clasificación 2->2->3.
Entrena con Adam (NumPy) sobre los datos disponibles (16 filas de paridad; 60 filas de la
tabla), varias semillas, y guarda la mejor por pérdida de entrenamiento en linea_base/.
Luego herramientas/evaluar.py mide en los mismos conjuntos que W4 y escribe eval.json.
"""
import os, json
import numpy as np

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def entrenar(X, y, h, nc, pasos=5000, lr=1e-2, semilla=0):
    r = np.random.default_rng(semilla); d = X.shape[1]
    W1 = r.normal(0, 1 / np.sqrt(d), (d, h)); b1 = np.zeros(h)
    W2 = r.normal(0, 1 / np.sqrt(h), (h, nc)); b2 = np.zeros(nc)
    P = [W1, b1, W2, b2]; m = [np.zeros_like(p) for p in P]; v = [np.zeros_like(p) for p in P]
    Y = np.eye(nc)[y]; perdida = None
    for t in range(1, pasos + 1):
        Z1 = X @ W1 + b1; A1 = np.maximum(Z1, 0); Z2 = A1 @ W2 + b2
        Z2 = Z2 - Z2.max(1, keepdims=True); Pm = np.exp(Z2); Pm /= Pm.sum(1, keepdims=True)
        perdida = float(-np.log(Pm[np.arange(len(y)), y] + 1e-12).mean())
        dZ2 = (Pm - Y) / len(X)
        g = [X.T @ (dZ2 @ W2.T * (Z1 > 0)), (dZ2 @ W2.T * (Z1 > 0)).sum(0), A1.T @ dZ2, dZ2.sum(0)]
        for i in range(4):
            m[i] = 0.9 * m[i] + 0.1 * g[i]; v[i] = 0.999 * v[i] + 0.001 * g[i] ** 2
            P[i] -= lr * (m[i] / (1 - 0.9 ** t)) / (np.sqrt(v[i] / (1 - 0.999 ** t)) + 1e-8)
    return P, perdida

def mejor_de(X, y, h, nc, semillas=10, **kw):
    mejor = None
    for s in range(semillas):
        P, L = entrenar(X, y, h, nc, semilla=s, **kw)
        if mejor is None or L < mejor[1]: mejor = (P, L, s)
    return mejor

if __name__ == "__main__":
    os.makedirs(f"{R}/linea_base", exist_ok=True)
    X = np.array([[(i >> (3 - j)) & 1 for j in range(4)] for i in range(16)], float); y = X.sum(1).astype(int) % 2
    P, L, s = mejor_de(X, y, 4, 2)
    np.savez(f"{R}/linea_base/paridad.npz", W1=P[0], b1=P[1], W2=P[2], b2=P[3], dominio=np.array("binario_4bits"))
    info = {"paridad": {"oculta": 4, "perdida_entrenamiento": L, "semilla": s}}

    D = np.genfromtxt(f"{R}/material_sintetico/tablas/clasificacion.csv", delimiter=",", skip_header=1)
    Xc, yc = D[:, :2], D[:, 2].astype(int)
    P, L, s = mejor_de(Xc, yc, 2, 3, pasos=8000)
    np.savez(f"{R}/linea_base/clasificacion.npz", W1=P[0], b1=P[1], W2=P[2], b2=P[3], dominio=np.array("tabla_largo_ancho"))
    info["clasificacion"] = {"oculta": 2, "perdida_entrenamiento": L, "semilla": s, "filas_entrenamiento": 60}
    json.dump(info, open(f"{R}/linea_base/entrenamiento.json", "w"), indent=1)
    print(json.dumps(info, indent=1))
