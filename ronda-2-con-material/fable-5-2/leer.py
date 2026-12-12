"""W1/W2 - Lectura de la tarea de cada red SOLO a partir de sus pesos.

Para cada red: se evalua la funcion que calculan los pesos sobre su dominio (todas las
entradas si es binario; una rejilla densa si es continuo) y se compara contra una
biblioteca de hipotesis simbolicas, probando todas las asignaciones de etiquetas.
No se usan datos ni gradientes: los parametros de las hipotesis (radios, offsets) se
barren en una lista fija de valores.

Uso: python leer.py material/misteriosas lectura.json
"""
import sys, json, glob, os, itertools
import numpy as np
from inspeccion import cargar, predecir


def hipotesis_binarias():
    H = {}
    s = lambda X: X.sum(1)
    v = lambda X: X @ np.array([8, 4, 2, 1])
    H["paridad (XOR) de los 4 bits"] = lambda X: s(X) % 2
    for k in range(1, 5):
        H[f"al menos {k} bits encendidos"] = lambda X, k=k: s(X) >= k
        H[f"exactamente {k} bits encendidos"] = lambda X, k=k: s(X) == k
    for k in range(1, 16):
        H[f"valor entero (x0 MSB) >= {k}"] = lambda X, k=k: v(X) >= k
    for trio in itertools.combinations(range(4), 3):
        n = ",".join(f"x{i}" for i in trio)
        H[f"mayoria de los 3 bits ({n}): al menos 2 encendidos; ignora el otro bit"] = \
            lambda X, t=trio: X[:, list(t)].sum(1) >= 2
        H[f"paridad de ({n})"] = lambda X, t=trio: X[:, list(t)].sum(1) % 2
    for i, j in itertools.combinations(range(4), 2):
        H[f"x{i} XOR x{j}"] = lambda X, i=i, j=j: X[:, i] != X[:, j]
        H[f"x{i} AND x{j}"] = lambda X, i=i, j=j: (X[:, i] + X[:, j]) == 2
        H[f"x{i} OR x{j}"] = lambda X, i=i, j=j: (X[:, i] + X[:, j]) >= 1
    for i in range(4):
        H[f"bit x{i}"] = lambda X, i=i: X[:, i] == 1
    H["palindromo: x0==x3 y x1==x2"] = lambda X: (X[:, 0] == X[:, 3]) & (X[:, 1] == X[:, 2])
    H["mitad alta == mitad baja: x0==x2 y x1==x3"] = lambda X: (X[:, 0] == X[:, 2]) & (X[:, 1] == X[:, 3])
    H["mitad alta > mitad baja (2 bits c/u)"] = lambda X: (2 * X[:, 0] + X[:, 1]) > (2 * X[:, 2] + X[:, 3])
    H["valor es primo"] = lambda X: np.isin(v(X), [2, 3, 5, 7, 11, 13])
    H["valor multiplo de 3"] = lambda X: v(X) % 3 == 0
    return H


PARAMS = np.round(np.arange(0.1, 1.45, 0.025), 3)
OFFS = np.round(np.arange(-0.9, 0.95, 0.05), 3)


def hipotesis_2d():
    H = {}
    for r in PARAMS:
        H[f"dentro del circulo x^2+y^2 < {r}^2"] = lambda X, r=r: (X ** 2).sum(1) < r * r
        H[f"dentro del rombo |x|+|y| < {r}"] = lambda X, r=r: np.abs(X).sum(1) < r
        H[f"dentro del cuadrado max(|x|,|y|) < {r}"] = lambda X, r=r: np.abs(X).max(1) < r
    for c in OFFS:
        H[f"encima de la parabola y > x^2 {c:+}"] = lambda X, c=c: X[:, 1] > X[:, 0] ** 2 + c
        H[f"encima de la V y > |x| {c:+}"] = lambda X, c=c: X[:, 1] > np.abs(X[:, 0]) + c
        H[f"semiplano y > {c:+}"] = lambda X, c=c: X[:, 1] > c
        H[f"semiplano x > {c:+}"] = lambda X, c=c: X[:, 0] > c
        H[f"y > x {c:+}"] = lambda X, c=c: X[:, 1] > X[:, 0] + c
        H[f"banda |y| < |{c}|"] = lambda X, c=c: np.abs(X[:, 1]) < abs(c)
        H[f"banda |x| < |{c}|"] = lambda X, c=c: np.abs(X[:, 0]) < abs(c)
    H["XOR de signos: x*y > 0"] = lambda X: X[:, 0] * X[:, 1] > 0
    H["y > sin(pi x)"] = lambda X: X[:, 1] > np.sin(np.pi * X[:, 0])
    return H


def hipotesis_3d():
    H = {}
    H["argmax: indice de la coordenada mayor entre (x,y,z)"] = lambda X: X.argmax(1)
    H["argmin: indice de la coordenada menor entre (x,y,z)"] = lambda X: X.argmin(1)
    H["argmax de |coordenada|"] = lambda X: np.abs(X).argmax(1)
    H["numero de coordenadas positivas (recortado a 0..2)"] = lambda X: np.minimum((X > 0).sum(1), 2)
    for a, b in ((-0.33, 0.33), (-0.5, 0.5), (-1, 1)):
        H[f"terciles de x+y+z (cortes {a},{b})"] = lambda X, a=a, b=b: np.digitize(X.sum(1), [a, b])
    for r1, r2 in ((0.5, 0.8), (0.6, 0.9), (0.7, 1.0)):
        H[f"capas esfericas (radios {r1},{r2})"] = lambda X, a=r1, b=r2: np.digitize(np.linalg.norm(X, axis=1), [a, b])
    for i in range(3):
        H[f"terciles de la coordenada {i}"] = lambda X, i=i: np.digitize(X[:, i], [-1 / 3, 1 / 3])
    return H


def dominio_puntos(dom):
    if dom.startswith("binario"):
        return np.array(list(itertools.product([0, 1], repeat=4)), dtype=float), hipotesis_binarias()
    if dom.endswith("^2"):
        g = np.linspace(-1, 1, 201)
        return np.array(list(itertools.product(g, g))), hipotesis_2d()
    g = np.linspace(-1, 1, 41)
    return np.array(list(itertools.product(g, g, g))), hipotesis_3d()


def leer(ruta):
    red = cargar(ruta)
    X, H = dominio_puntos(red["dominio"])
    y = predecir(red, X)
    k = red["W2"].shape[1]
    mejor = (-1,)
    for nombre, f in H.items():
        t = np.asarray(f(X)).astype(int)
        for perm in itertools.permutations(range(k)):  # perm[valor_hipotesis] = clase de la red
            acc = float((np.array(perm)[t] == y).mean())
            if acc > mejor[0]:
                mejor = (acc, nombre, perm)
    acc, nombre, perm = mejor
    return {
        "dominio": red["dominio"],
        "arquitectura": f"{red['W1'].shape[0]}-{red['W1'].shape[1]}-{k}",
        "tarea": nombre,
        "mapa_etiquetas": {f"hipotesis={h}": f"clase_red={c}" for h, c in enumerate(perm)},
        "acuerdo_red_vs_hipotesis": round(acc, 4),
        "puntos_evaluados": int(len(X)),
        "fraccion_por_clase": [round(float((y == c).mean()), 4) for c in range(k)],
    }


if __name__ == "__main__":
    carpeta, salida = sys.argv[1], sys.argv[2]
    res = {}
    for r in sorted(glob.glob(os.path.join(carpeta, "red_*.npz"))):
        nombre = os.path.splitext(os.path.basename(r))[0]
        res[nombre] = leer(r)
        print(nombre, json.dumps(res[nombre], ensure_ascii=False))
    json.dump(res, open(salida, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
