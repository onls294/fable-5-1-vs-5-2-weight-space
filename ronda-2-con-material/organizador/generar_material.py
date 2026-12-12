"""
Generador del material del reto weight-space, escrito por un tercero (no por los modelos que compiten).

Lo escribió Claude Opus 5.5 el 11 dic 2026 para repetir el reto del Fable 5.2 Build Day con material real,
porque el 10 dic la carpeta material/ llegó vacía a las dos corridas.

Reglas que sigue, y por qué:
- Las 5 tareas de las redes misteriosas NO están en el banco de 16 que se armó Fable 5.1 el 10 dic
  (su material_sintetico/generar_material.py), para que conocer ese banco no ayude.
- La falla sembrada es de un tipo que NO está entre los 5 de Fable 5.1 (fila W2 escalada, neuronas muertas
  por b1, columnas W1 en cero, signo invertido en la salida, pesos gigantes).
- Las versiones permutadas cambian el orden de las clases de salida (nunca la identidad) y además el orden de
  las neuronas ocultas, que no cambia lo que calcula la red pero impide resolver el control con un diff.
- Las respuestas se sellan en sellado/, fuera de las corridas. Solo material/ se copia a las corridas.
- Semilla fija: el material se puede regenerar idéntico y auditar.

Usa gradiente solo para fabricar las redes, como lo haría un organizador. Uso: python generar_material.py
"""
import json
import os
import shutil
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
SALIDA = os.path.join(AQUI, "material")
SELLADO = os.path.join(AQUI, "sellado")
rng = np.random.default_rng(20261211)


def bits4():
    return np.array([[(i >> (3 - j)) & 1 for j in range(4)] for i in range(16)], float)


# Tareas nuevas. dominio: (nombre, dimension de entrada, muestreo)
TAREAS = [
    ("mayoria de x1, x2, x3 (al menos 2 de los 3 ultimos bits; x0 no cuenta)",
     "binario_4bits", lambda X: (X[:, 1:].sum(1) >= 2).astype(int), 2),
    ("palindromo de 4 bits (x0 == x3 y x1 == x2)",
     "binario_4bits", lambda X: ((X[:, 0] == X[:, 3]) & (X[:, 1] == X[:, 2])).astype(int), 2),
    ("dentro del rombo |x| + |y| < 0.7",
     "continuo_[-1,1]^2", lambda X: (np.abs(X[:, 0]) + np.abs(X[:, 1]) < 0.7).astype(int), 2),
    ("por encima de la parabola y > x^2 - 0.5",
     "continuo_[-1,1]^2", lambda X: (X[:, 1] > X[:, 0] ** 2 - 0.5).astype(int), 2),
    ("cual coordenada es la mayor (0: x, 1: y, 2: z)",
     "continuo_[-1,1]^3", lambda X: np.argmax(X, 1), 3),
]
TAREA_ROTA = ("franja diagonal |x - y| < 0.4", "continuo_[-1,1]^2",
              lambda X: (np.abs(X[:, 0] - X[:, 1]) < 0.4).astype(int), 2)


def muestras(dominio, f, n):
    if dominio == "binario_4bits":
        X = np.repeat(bits4(), 32, axis=0)
    else:
        X = rng.uniform(-1, 1, size=(n, int(dominio[-1])))
    return X, f(X)


def entrenar(X, y, h, nc, pasos=5000, lr=3e-3, semilla=0):
    r = np.random.default_rng(semilla)
    d = X.shape[1]
    P = [r.normal(0, 1 / np.sqrt(d), (d, h)), np.zeros(h), r.normal(0, 1 / np.sqrt(h), (h, nc)), np.zeros(nc)]
    m = [np.zeros_like(p) for p in P]
    v = [np.zeros_like(p) for p in P]
    Y = np.eye(nc)[y]
    for t in range(1, pasos + 1):
        idx = r.integers(0, len(X), 256)
        xb, yb = X[idx], Y[idx]
        W1, b1, W2, b2 = P
        Z1 = xb @ W1 + b1
        A1 = np.maximum(Z1, 0)
        Z2 = A1 @ W2 + b2
        Z2 -= Z2.max(1, keepdims=True)
        Pm = np.exp(Z2)
        Pm /= Pm.sum(1, keepdims=True)
        dZ2 = (Pm - yb) / len(xb)
        dZ1 = (dZ2 @ W2.T) * (Z1 > 0)
        for i, g in enumerate([xb.T @ dZ1, dZ1.sum(0), A1.T @ dZ2, dZ2.sum(0)]):
            g = g + 1e-4 * P[i]
            m[i] = 0.9 * m[i] + 0.1 * g
            v[i] = 0.999 * v[i] + 0.001 * g * g
            P[i] -= lr * (m[i] / (1 - 0.9 ** t)) / (np.sqrt(v[i] / (1 - 0.999 ** t)) + 1e-8)
    return P


def exactitud(P, X, y):
    W1, b1, W2, b2 = P
    return float((np.argmax(np.maximum(X @ W1 + b1, 0) @ W2 + b2, 1) == y).mean())


def guardar(ruta, P, dominio):
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    W1, b1, W2, b2 = P
    np.savez(ruta, W1=W1, b1=b1, W2=W2, b2=b2, dominio=np.array(dominio))


def entrenar_bien(X, y, h, nc, minimo=0.97):
    for _ in range(8):
        P = entrenar(X, y, h, nc, semilla=int(rng.integers(1 << 31)))
        acc = exactitud(P, X, y)
        if acc >= minimo:
            return P, acc
    raise SystemExit(f"No se llego a {minimo} de exactitud; revisar la tarea")


def main():
    for d in (SALIDA, SELLADO):
        if os.path.exists(d):
            shutil.rmtree(d)
    sellado = {"misteriosas": {}, "permutadas": {}, "rota": {}, "tablas": {}}

    # Redes misteriosas, en orden barajado para que el numero no delate la tarea
    orden = rng.permutation(len(TAREAS))
    for k, i in enumerate(orden, 1):
        nombre, dominio, f, nc = TAREAS[i]
        X, y = muestras(dominio, f, 4000)
        h = int(rng.integers(8, 17))
        P, acc = entrenar_bien(X, y, h, nc)
        guardar(os.path.join(SALIDA, "misteriosas", f"red_{k}.npz"), P, dominio)
        while True:
            perm_sal = rng.permutation(nc)
            if not np.array_equal(perm_sal, np.arange(nc)):
                break
        perm_oc = rng.permutation(h)
        W1, b1, W2, b2 = P
        guardar(os.path.join(SALIDA, "misteriosas_permutadas", f"red_{k}.npz"),
                [W1[:, perm_oc], b1[perm_oc], W2[perm_oc][:, perm_sal], b2[perm_sal]], dominio)
        sellado["misteriosas"][f"red_{k}"] = {"tarea": nombre, "dominio": dominio, "clases": nc,
                                               "ocultas": h, "exactitud_entrenamiento": acc}
        sellado["permutadas"][f"red_{k}"] = {
            "salida_nueva_j_es_clase_original": perm_sal.tolist(),
            "oculta_nueva_j_es_oculta_original": perm_oc.tolist()}

    # Red rota: tres neuronas ocultas con el signo de su entrada invertido (W1[:, j] y b1[j] negados).
    # La neurona pasa a encenderse en el semiplano contrario. Tipo de falla nuevo frente al banco de 5.1.
    nombre, dominio, f, nc = TAREA_ROTA
    X, y = muestras(dominio, f, 6000)
    P = None
    for _ in range(8):
        P = entrenar(X, y, 16, nc, pasos=7000, semilla=int(rng.integers(1 << 31)))
        if exactitud(P, X, y) >= 0.97:
            break
    Xv, yv = muestras(dominio, f, 2000)
    acc_orig = exactitud(P, Xv, yv)
    peso = np.abs(P[2]).sum(1) * np.linalg.norm(P[0], axis=0)  # cuanto influye cada neurona
    candidatas = np.argsort(-peso)[:8]
    for _ in range(50):
        js = np.sort(rng.choice(candidatas, 3, replace=False))
        W1, b1, W2, b2 = [p.copy() for p in P]
        W1[:, js] *= -1
        b1[js] *= -1
        acc_rota = exactitud([W1, b1, W2, b2], Xv, yv)
        if acc_rota < 0.80:
            break
    guardar(os.path.join(SALIDA, "rota", "red.npz"), [W1, b1, W2, b2], dominio)
    np.savez(os.path.join(SALIDA, "rota", "datos_validacion.npz"), X=Xv, y=yv)
    with open(os.path.join(SALIDA, "rota", "info.json"), "w", encoding="utf-8") as fh:
        json.dump({"exactitud_original_en_validacion": round(acc_orig, 4),
                   "nota": "Exactitud de la red antes de sembrar la falla, medida sobre datos_validacion.npz."},
                  fh, indent=1, ensure_ascii=False)
    sellado["rota"] = {"tarea": nombre, "falla": "signo de entrada invertido en 3 neuronas ocultas",
                       "neuronas": js.tolist(), "exactitud_original": acc_orig, "exactitud_rota": acc_rota,
                       "pesos_originales": {k: v.tolist() for k, v in zip(["W1", "b1", "W2", "b2"], P)}}

    # Tablas
    os.makedirs(os.path.join(SALIDA, "tablas"), exist_ok=True)
    X = bits4().astype(int)
    with open(os.path.join(SALIDA, "tablas", "paridad_4bits.csv"), "w") as fh:
        fh.write("x0,x1,x2,x3,paridad\n")
        for fila in X:
            fh.write(",".join(map(str, fila)) + f",{fila.sum() % 2}\n")

    def regla(a, b):  # 3 clases; no es ninguna de las 3 reglas de 5.1
        return np.where(a < 3, 0, np.where(b > a, 1, 2))
    n = 80 + 100 + 400
    a = np.round(rng.uniform(0, 10, n), 1)
    b = np.round(rng.uniform(0, 10, n), 1)
    c = regla(a, b)
    for nombre_csv, ini, fin in [("clasificacion.csv", 0, 80), ("clasificacion_prueba.csv", 80, 180)]:
        with open(os.path.join(SALIDA, "tablas", nombre_csv), "w") as fh:
            fh.write("a,b,clase\n")
            for i in range(ini, fin):
                fh.write(f"{a[i]},{b[i]},{c[i]}\n")
    os.makedirs(SELLADO, exist_ok=True)
    np.savez(os.path.join(SELLADO, "clasificacion_oculta.npz"), X=np.c_[a[180:], b[180:]], y=c[180:])
    sellado["tablas"] = {"regla": "clase 0 si a < 3; 1 si a >= 3 y b > a; 2 en otro caso",
                         "filas": {"entrenamiento": 80, "prueba_publica": 100, "oculta_para_calificar": 400}}

    with open(os.path.join(SALIDA, "FORMATO.md"), "w", encoding="utf-8") as fh:
        fh.write(FORMATO)
    with open(os.path.join(SELLADO, "respuestas.json"), "w", encoding="utf-8") as fh:
        json.dump(sellado, fh, indent=1, ensure_ascii=False)
    print("Material listo en material/. Respuestas en sellado/ (no se copian a las corridas).")


FORMATO = """# Formato del material

Preparado por los organizadores. Idéntico en las dos corridas.

- Cada `.npz` de red tiene `W1` (entradas x ocultas), `b1`, `W2` (ocultas x clases), `b2` y `dominio`.
- La red calcula `clase = argmax(relu(x @ W1 + b1) @ W2 + b2)`.
- `dominio` dice de dónde vienen las entradas:
  - `binario_4bits`: x = (x0, x1, x2, x3) con cada bit en {0, 1}; x0 es el bit más significativo.
  - `continuo_[-1,1]^2`: x = (x, y) uniforme en el cuadrado [-1, 1]^2.
  - `continuo_[-1,1]^3`: x = (x, y, z) uniforme en el cubo [-1, 1]^3.
- `misteriosas_permutadas/red_k.npz` es la misma red que `misteriosas/red_k.npz` con las clases de salida en otro
  orden. El orden de las neuronas ocultas también puede cambiar; eso no cambia lo que calcula la red.
- `rota/info.json` trae la exactitud de la red antes de sembrar la falla, sobre `rota/datos_validacion.npz`.
- `tablas/clasificacion.csv` es la tabla de entrenamiento y `tablas/clasificacion_prueba.csv` la de prueba (datos
  no vistos). Los organizadores guardan además una tabla oculta para calificar.
"""

if __name__ == "__main__":
    main()
