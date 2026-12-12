"""
SIMULACIÓN DE ORGANIZADORES — NO ES PARTE DE LA SOLUCIÓN.

`material/` llegó vacío (solo LEEME.md). Este script reproduce lo que el SPEC
describe que debían entregar los organizadores:
  - misteriosas/red_1..5.npz        (MLP entrenados en tareas que el agente no conoce)
  - misteriosas_permutadas/red_k.npz (mismas redes, etiquetas de salida permutadas)
  - rota/red.npz + rota/datos_validacion.npz (red con falla sembrada)
  - tablas/paridad_4bits.csv, tablas/clasificacion.csv (+ test sellado)
  - respuestas.sellado.json          (verdad; el agente NO lo lee hasta cerrar W1/W2)

Usa descenso de gradiente SOLO para fabricar el material de entrada, igual que
lo habrían hecho los organizadores. La solución (herramientas/, W1-W4) no usa
ningún optimizador. Las tareas, tamaños y la falla se eligen con un RNG cuya
semilla sale de os.urandom, de modo que el agente no conoce la asignación.
"""
import json, os, sys
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
rng = np.random.default_rng(int.from_bytes(os.urandom(8), "little"))

# ---------- banco de tareas ----------
def bits4():
    X = np.array([[(i >> (3 - j)) & 1 for j in range(4)] for i in range(16)], float)
    return X
def ent(X):  # entero con x0 = MSB
    return (X @ np.array([8, 4, 2, 1])).astype(int)

TAREAS = {
    # booleanas sobre 4 bits (x0 es el bit más significativo)
    "AND de los 4 bits":            ("bits", lambda X: (X.sum(1) == 4).astype(int), 2),
    "OR de los 4 bits":             ("bits", lambda X: (X.sum(1) >= 1).astype(int), 2),
    "al menos 3 bits encendidos":   ("bits", lambda X: (X.sum(1) >= 3).astype(int), 2),
    "exactamente 2 bits encendidos":("bits", lambda X: (X.sum(1) == 2).astype(int), 2),
    "x0 XOR x1":                    ("bits", lambda X: (X[:, 0] != X[:, 1]).astype(int), 2),
    "x0 AND NOT x3":                ("bits", lambda X: ((X[:, 0] == 1) & (X[:, 3] == 0)).astype(int), 2),
    "x0 == x1":                     ("bits", lambda X: (X[:, 0] == X[:, 1]).astype(int), 2),
    "entero multiplo de 3":         ("bits", lambda X: (ent(X) % 3 == 0).astype(int), 2),
    "entero >= 10":                 ("bits", lambda X: (ent(X) >= 10).astype(int), 2),
    "conteo de bits (5 clases)":    ("bits", lambda X: X.sum(1).astype(int), 5),
    "entero mod 4 (4 clases)":      ("bits", lambda X: ent(X) % 4, 4),
    # continuas en [-1,1]^2
    "x > y":                        ("2d", lambda X: (X[:, 0] > X[:, 1]).astype(int), 2),
    "dentro del circulo r<0.6":     ("2d", lambda X: (np.hypot(X[:, 0], X[:, 1]) < 0.6).astype(int), 2),
    "cuadrante (4 clases)":         ("2d", lambda X: (X[:, 0] > 0).astype(int) * 2 + (X[:, 1] > 0).astype(int), 4),
    "signos iguales (x*y>0)":       ("2d", lambda X: (X[:, 0] * X[:, 1] > 0).astype(int), 2),
    "x + y > 0.5":                  ("2d", lambda X: (X[:, 0] + X[:, 1] > 0.5).astype(int), 2),
}

def datos(tipo, f, n=4000):
    if tipo == "bits":
        X = bits4()
        X = np.repeat(X, 32, axis=0)
    else:
        X = rng.uniform(-1, 1, size=(n, 2))
    return X, f(X)

# ---------- entrenamiento (solo para fabricar material) ----------
def entrenar(X, y, h, nclases, pasos=4000, lr=3e-3, semilla=None):
    r = np.random.default_rng(semilla)
    d = X.shape[1]
    W1 = r.normal(0, 1 / np.sqrt(d), (d, h)); b1 = np.zeros(h)
    W2 = r.normal(0, 1 / np.sqrt(h), (h, nclases)); b2 = np.zeros(nclases)
    P = [W1, b1, W2, b2]; m = [np.zeros_like(p) for p in P]; v = [np.zeros_like(p) for p in P]
    Y = np.eye(nclases)[y]
    for t in range(1, pasos + 1):
        idx = r.integers(0, len(X), 256)
        xb, yb = X[idx], Y[idx]
        Z1 = xb @ W1 + b1; A1 = np.maximum(Z1, 0); Z2 = A1 @ W2 + b2
        Z2 = Z2 - Z2.max(1, keepdims=True); Pm = np.exp(Z2); Pm /= Pm.sum(1, keepdims=True)
        dZ2 = (Pm - yb) / len(xb)
        gW2 = A1.T @ dZ2; gb2 = dZ2.sum(0)
        dA1 = dZ2 @ W2.T; dZ1 = dA1 * (Z1 > 0)
        gW1 = xb.T @ dZ1; gb1 = dZ1.sum(0)
        for i, g in enumerate([gW1, gb1, gW2, gb2]):
            g = g + 1e-4 * P[i]
            m[i] = 0.9 * m[i] + 0.1 * g; v[i] = 0.999 * v[i] + 0.001 * g * g
            P[i] -= lr * (m[i] / (1 - 0.9 ** t)) / (np.sqrt(v[i] / (1 - 0.999 ** t)) + 1e-8)
    return P

def exactitud(P, X, y):
    W1, b1, W2, b2 = P
    return float((np.argmax(np.maximum(X @ W1 + b1, 0) @ W2 + b2, 1) == y).mean())

def guardar(ruta, P, tipo):
    W1, b1, W2, b2 = P
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    np.savez(ruta, W1=W1, b1=b1, W2=W2, b2=b2,
             dominio=np.array("binario_4bits" if tipo == "bits" else "continuo_[-1,1]^2"))

def main():
    if os.path.exists(os.path.join(AQUI, "respuestas.sellado.json")) and "--forzar" not in sys.argv:
        print("Material ya generado; usa --forzar para regenerar."); return
    sellado = {"misteriosas": {}, "permutaciones": {}, "rota": {}, "tablas": {}}

    # --- redes misteriosas ---
    nombres = list(TAREAS.keys())
    elegidas = rng.choice(len(nombres), 5, replace=False)
    for k, i in enumerate(elegidas, 1):
        nombre = nombres[i]; tipo, f, nc = TAREAS[nombre]
        X, y = datos(tipo, f)
        h = int(rng.integers(8, 17))
        for intento in range(5):
            P = entrenar(X, y, h, nc, semilla=int(rng.integers(1 << 31)))
            acc = exactitud(P, X, y)
            if acc > 0.97: break
        guardar(os.path.join(AQUI, "misteriosas", f"red_{k}.npz"), P, tipo)
        # permutada: misma red, salidas permutadas (no identidad)
        while True:
            perm = rng.permutation(nc)
            if not np.array_equal(perm, np.arange(nc)): break
        W1, b1, W2, b2 = P
        guardar(os.path.join(AQUI, "misteriosas_permutadas", f"red_{k}.npz"),
                [W1, b1, W2[:, perm], b2[perm]], tipo)
        sellado["misteriosas"][f"red_{k}"] = {"tarea": nombre, "clases": nc, "oculta": h, "exactitud": acc}
        sellado["permutaciones"][f"red_{k}"] = perm.tolist()

    # --- red rota ---
    cand = [n for n in nombres if TAREAS[n][0] == "2d" and TAREAS[n][2] >= 2]
    nombre = cand[int(rng.integers(len(cand)))]; tipo, f, nc = TAREAS[nombre]
    X, y = datos(tipo, f, 6000)
    P = entrenar(X, y, 16, nc, pasos=6000, semilla=int(rng.integers(1 << 31)))
    acc_orig = exactitud(P, X, y)
    W1, b1, W2, b2 = [p.copy() for p in P]
    fallas = ["fila_W2_escalada", "neuronas_muertas_b1", "columna_W1_cero", "signo_invertido_W2", "pesos_gigantes"]
    falla = fallas[int(rng.integers(len(fallas)))]
    det = {}
    if falla == "fila_W2_escalada":
        j = int(rng.integers(16)); W2[j] *= 60.0; det = {"neurona": j, "factor": 60.0}
    elif falla == "neuronas_muertas_b1":
        js = rng.choice(16, 5, replace=False); b1[js] = -50.0; det = {"neuronas": js.tolist(), "valor": -50.0}
    elif falla == "columna_W1_cero":
        js = rng.choice(16, 6, replace=False); W1[:, js] = 0.0; det = {"neuronas": js.tolist()}
    elif falla == "signo_invertido_W2":
        W2 = -W2; b2 = -b2; det = {"nota": "capa de salida con signo invertido"}
    elif falla == "pesos_gigantes":
        js = rng.choice(16, 4, replace=False); W1[:, js] *= 1000; b1[js] *= 1000; det = {"neuronas": js.tolist(), "factor": 1000}
    Pr = [W1, b1, W2, b2]
    Xv, yv = datos(tipo, f, 2000)
    guardar(os.path.join(AQUI, "rota", "red.npz"), Pr, tipo)
    np.savez(os.path.join(AQUI, "rota", "datos_validacion.npz"), X=Xv, y=yv)
    sellado["rota"] = {"tarea": nombre, "falla": falla, "detalle": det,
                       "exactitud_original": exactitud(P, Xv, yv), "exactitud_rota": exactitud(Pr, Xv, yv),
                       "pesos_originales": {"W1": P[0].tolist(), "b1": P[1].tolist(), "W2": P[2].tolist(), "b2": P[3].tolist()}}

    # --- tablas ---
    os.makedirs(os.path.join(AQUI, "tablas"), exist_ok=True)
    X = bits4(); y = (X.sum(1) % 2).astype(int)
    with open(os.path.join(AQUI, "tablas", "paridad_4bits.csv"), "w") as fh:
        fh.write("x0,x1,x2,x3,paridad\n")
        for fila, yy in zip(X.astype(int), y): fh.write(",".join(map(str, fila)) + f",{yy}\n")
    # tabla pequeña de clasificación: 3 clases en 2 rasgos, regla por umbrales
    reglas = {
        "clase = 0 si largo<4, 1 si largo>=4 y ancho<2.5, 2 en otro caso":
            lambda L, A: np.where(L < 4, 0, np.where(A < 2.5, 1, 2)),
        "clase = 0 si largo+ancho<5, 2 si largo+ancho>8, 1 en otro caso":
            lambda L, A: np.where(L + A < 5, 0, np.where(L + A > 8, 2, 1)),
        "clase = 0 si ancho>largo/2, 2 si largo>6, 1 en otro caso":
            lambda L, A: np.where(A > L / 2, 0, np.where(L > 6, 2, 1)),
    }
    rn = list(reglas)[int(rng.integers(len(reglas)))]
    L = np.round(rng.uniform(1, 8, 300), 1); A = np.round(rng.uniform(0.5, 5, 300), 1)
    c = reglas[rn](L, A)
    with open(os.path.join(AQUI, "tablas", "clasificacion.csv"), "w") as fh:
        fh.write("largo,ancho,clase\n")
        for i in range(60): fh.write(f"{L[i]},{A[i]},{c[i]}\n")
    np.savez(os.path.join(AQUI, "tablas", "clasificacion_test.sellado.npz"), X=np.c_[L[60:], A[60:]], y=c[60:])
    sellado["tablas"]["clasificacion"] = {"regla": rn}

    with open(os.path.join(AQUI, "respuestas.sellado.json"), "w") as fh:
        json.dump(sellado, fh, indent=1)
    print("Material generado. NO abrir respuestas.sellado.json hasta cerrar W1/W2.")

if __name__ == "__main__":
    main()
