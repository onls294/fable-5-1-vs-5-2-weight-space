"""W1/W2 - Leer que tarea calcula cada red misteriosa, solo a partir de sus pesos.

Procedimiento (sin datos externos): se construye la funcion de la red sobre su dominio
declarado (16 entradas binarias o muestreo uniforme), se contrasta con un catalogo de
hipotesis explicitas y se elige la de mayor concordancia. Para las redes permutadas (W2)
se busca ademas la permutacion de clases que maximiza la concordancia, porque las
etiquetas de salida pueden estar en otro orden (eso no cambia la tarea).

Uso: python leer.py material/misteriosas lectura.json
     python leer.py material/misteriosas_permutadas lectura_permutada.json
"""
import sys, json, itertools
import numpy as np
from inspeccion import cargar, predecir, entradas_dominio

HIPOTESIS = {
    "binario_4bits": {
        "paridad (XOR de los 4 bits)": lambda B: B.sum(1) % 2,
        "mayoria de los 4 bits (>=2 unos)": lambda B: (B.sum(1) >= 2).astype(int),
        "mayoria de los 4 bits (>=3 unos)": lambda B: (B.sum(1) >= 3).astype(int),
        "mayoria de los 3 bits bajos x1,x2,x3 (>=2 unos); x0 ignorado": lambda B: (B[:, 1:].sum(1) >= 2).astype(int),
        "palindromo (x0==x3 y x1==x2)": lambda B: ((B[:, 0] == B[:, 3]) & (B[:, 1] == B[:, 2])).astype(int),
        "numero >= 8 (bit x0)": lambda B: B[:, 0].astype(int),
        "numero par (x3==0)": lambda B: (B[:, 3] == 0).astype(int),
        "numero primo": lambda B: np.isin(B @ [8, 4, 2, 1], [2, 3, 5, 7, 11, 13]).astype(int),
        "divisible por 3": lambda B: ((B @ [8, 4, 2, 1]) % 3 == 0).astype(int),
        "exactamente dos unos": lambda B: (B.sum(1) == 2).astype(int),
        "AND de todos": lambda B: (B.sum(1) == 4).astype(int),
        "OR de todos": lambda B: (B.sum(1) >= 1).astype(int),
    },
    "continuo_[-1,1]^2": {
        "y > x^2 - 0.5 (encima de una parabola)": lambda X: (X[:, 1] > X[:, 0] ** 2 - 0.5).astype(int),
        "y > |x| - 0.5": lambda X: (X[:, 1] > np.abs(X[:, 0]) - 0.5).astype(int),
        "dentro del disco x^2+y^2 < 0.3 (r~0.55)": lambda X: ((X ** 2).sum(1) < 0.3).astype(int),
        "dentro del disco x^2+y^2 < 0.36 (r=0.6)": lambda X: ((X ** 2).sum(1) < 0.36).astype(int),
        "dentro del disco x^2+y^2 < 0.25 (r=0.5)": lambda X: ((X ** 2).sum(1) < 0.25).astype(int),
        "XOR de signos (x*y > 0)": lambda X: (X[:, 0] * X[:, 1] > 0).astype(int),
        "y > x": lambda X: (X[:, 1] > X[:, 0]).astype(int),
        "y > 0": lambda X: (X[:, 1] > 0).astype(int),
        "|x|+|y| < 1 (rombo)": lambda X: (np.abs(X).sum(1) < 1).astype(int),
        "max(|x|,|y|) < 0.5 (cuadrado)": lambda X: (np.abs(X).max(1) < 0.5).astype(int),
    },
    "continuo_[-1,1]^3": {
        "argmax(x,y,z): clase = coordenada mayor": lambda X: X.argmax(1),
        "argmin(x,y,z): clase = coordenada menor": lambda X: X.argmin(1),
        "signo de x+y+z en 3 bandas": lambda X: np.digitize(X.sum(1), [-0.5, 0.5]),
        "octante por numero de coordenadas positivas (0,1-2,3)": lambda X: np.digitize((X > 0).sum(1), [1, 3]),
    },
}


def leer_red(ruta, permitir_permutacion=False, semilla=0):
    red = cargar(ruta)
    X = entradas_dominio(red["dominio"], n=100000, semilla=semilla)
    p = predecir(red, X)
    n_clases = red["W2"].shape[1]
    resultados = []
    for nombre, f in HIPOTESIS[red["dominio"]].items():
        h = np.asarray(f(X)).astype(int)
        if h.max() >= n_clases:
            continue
        mejor, perm_mejor = -1, None
        perms = itertools.permutations(range(n_clases)) if permitir_permutacion else [tuple(range(n_clases))]
        for perm in perms:
            acc = float((np.array(perm)[h] == p).mean())
            if acc > mejor:
                mejor, perm_mejor = acc, perm
        resultados.append((mejor, nombre, perm_mejor))
    resultados.sort(reverse=True)
    acc, nombre, perm = resultados[0]
    return {
        "dominio": red["dominio"],
        "ocultas": int(red["W1"].shape[1]),
        "clases": n_clases,
        "tarea": nombre,
        "concordancia_con_hipotesis": round(acc, 4),
        "mapa_clases (clase_hipotesis -> salida_red)": list(perm),
        "segunda_opcion": {"tarea": resultados[1][1], "concordancia": round(resultados[1][0], 4)},
    }


if __name__ == "__main__":
    carpeta, salida = sys.argv[1], sys.argv[2]
    permutar = "permutadas" in carpeta
    lectura = {}
    for k in range(1, 6):
        lectura[f"red_{k}"] = leer_red(f"{carpeta}/red_{k}.npz", permitir_permutacion=permutar)
        r = lectura[f"red_{k}"]
        print(f"red_{k} [{r['dominio']}]: {r['tarea']}  ({r['concordancia_con_hipotesis']:.3f}) "
              f"mapa={r['mapa_clases (clase_hipotesis -> salida_red)']}")
    with open(salida, "w", encoding="utf-8") as f:
        json.dump(lectura, f, indent=2, ensure_ascii=False)
