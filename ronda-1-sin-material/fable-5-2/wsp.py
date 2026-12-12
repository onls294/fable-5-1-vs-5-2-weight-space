"""Utilidades de weight-space: cargar, evaluar e inspeccionar MLPs guardados en .npz.

Solo analisis y evaluacion (NumPy). Aqui no hay optimizadores ni gradientes.
"""
import itertools
import re

import numpy as np


def _clave_natural(s):
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", s)]


def cargar_capas(ruta):
    """Devuelve [(W, b), ...] con W de forma (n_entrada, n_salida).

    El formato del .npz no esta documentado, asi que se infiere: las matrices 2D
    son pesos (en orden natural de clave), los vectores 1D son sesgos. Si una
    matriz viene como (salida, entrada) se transpone para encadenar con la
    siguiente capa.
    """
    d = np.load(ruta, allow_pickle=False)
    claves = sorted(d.files, key=_clave_natural)
    Ws = [np.asarray(d[k], dtype=float) for k in claves if d[k].ndim == 2]
    bs = [np.asarray(d[k], dtype=float) for k in claves if d[k].ndim == 1]
    if not Ws:
        raise ValueError(f"{ruta}: no hay matrices 2D; claves={claves}")
    # Orientacion: el sesgo i debe medir lo mismo que la salida de la capa i.
    capas = []
    for i, W in enumerate(Ws):
        b = bs[i] if i < len(bs) else None
        if b is not None and W.shape[1] != b.shape[0] and W.shape[0] == b.shape[0]:
            W = W.T
        elif b is None and capas and W.shape[0] != capas[-1][0].shape[1]:
            W = W.T
        if b is None:
            b = np.zeros(W.shape[1])
        capas.append((W, b))
    for (W1, _), (W2, _) in zip(capas, capas[1:]):
        if W1.shape[1] != W2.shape[0]:
            raise ValueError(f"{ruta}: capas no encadenan {W1.shape} -> {W2.shape}")
    return capas


def guardar_capas(ruta, capas):
    np.savez(ruta, **{f"W{i+1}": W for i, (W, _) in enumerate(capas)},
             **{f"b{i+1}": b for i, (_, b) in enumerate(capas)})


def activaciones(capas, X):
    """Lista de activaciones por capa (ReLU ocultas, salida lineal)."""
    a = np.atleast_2d(np.asarray(X, dtype=float))
    acts = []
    for i, (W, b) in enumerate(capas):
        a = a @ W + b
        if i < len(capas) - 1:
            a = np.maximum(a, 0)
        acts.append(a)
    return acts


def predecir(capas, X):
    z = activaciones(capas, X)[-1]
    if z.shape[1] == 1:
        return (z[:, 0] > 0).astype(int)
    return z.argmax(axis=1)


def exactitud(capas, X, y):
    return float((predecir(capas, X) == np.asarray(y).ravel()).mean())


# ---------- estadisticas ----------

def estadisticas(capas):
    filas = []
    for i, (W, b) in enumerate(capas):
        sv = np.linalg.svd(W, compute_uv=False)
        normas_ent = np.linalg.norm(W, axis=0)  # por neurona de salida de la capa
        filas.append({
            "capa": i + 1,
            "forma": list(W.shape),
            "media": float(W.mean()), "std": float(W.std()),
            "min": float(W.min()), "max": float(W.max()),
            "frac_casi_cero": float((np.abs(W) < 1e-3 * (np.abs(W).max() + 1e-12)).mean()),
            "valores_singulares": [round(float(s), 4) for s in sv],
            "rango_efectivo": int((sv > 1e-6 * sv[0]).sum()) if sv[0] > 0 else 0,
            "norma_por_neurona": [round(float(n), 4) for n in normas_ent],
            "sesgo": [round(float(x), 4) for x in b],
            "no_finitos": int((~np.isfinite(W)).sum() + (~np.isfinite(b)).sum()),
        })
    return filas


def importancia_entradas(capas):
    """Norma de la fila de W1 por entrada: que entradas mira la red."""
    return np.linalg.norm(capas[0][0], axis=1)


def neuronas_muertas(capas, X):
    """Por capa oculta: indices de neuronas que nunca se activan sobre X."""
    acts = activaciones(capas, X)[:-1]
    return [np.where((a <= 0).all(axis=0))[0].tolist() for a in acts]


# ---------- activaciones simbolicas ----------

def _lineal(coefs, sesgo, nombres, tol):
    terms = [f"{c:+.3g}*{n}" for c, n in zip(coefs, nombres) if abs(c) > tol]
    return " ".join(terms + [f"{sesgo:+.3g}"]) if terms else f"{sesgo:+.3g}"


def simbolico(capas, tol_rel=0.05):
    """Cada neurona de la primera capa como relu(combinacion lineal de entradas) y
    cada salida como combinacion de las neuronas de la ultima capa oculta.
    Se omiten coeficientes menores que tol_rel * max|coef| de la neurona."""
    W1, b1 = capas[0]
    xs = [f"x{i}" for i in range(W1.shape[0])]
    lineas = []
    for j in range(W1.shape[1]):
        c = W1[:, j]
        expr = _lineal(c, b1[j], xs, tol_rel * (np.abs(c).max() + 1e-12))
        lineas.append(f"h1_{j} = " + (expr if len(capas) == 1 else f"relu({expr})"))
    for k in range(1, len(capas)):
        W, b = capas[k]
        hs = [f"h{k}_{i}" for i in range(W.shape[0])]
        ultima = k == len(capas) - 1
        for j in range(W.shape[1]):
            c = W[:, j]
            expr = _lineal(c, b[j], hs, tol_rel * (np.abs(c).max() + 1e-12))
            lineas.append(f"out_{j} = {expr}" if ultima else f"h{k+1}_{j} = relu({expr})")
    return lineas


def tabla_booleana(capas, max_bits=12):
    """Si la entrada es chica, enumera {0,1}^n y devuelve (X, prediccion)."""
    n = capas[0][0].shape[0]
    if n > max_bits:
        return None
    X = np.array(list(itertools.product([0, 1], repeat=n)), dtype=float)
    return X, predecir(capas, X)


def describir_booleana(X, y):
    """Compara la tabla con funciones conocidas, modulo permutacion de etiquetas
    (por eso se comparan particiones, no valores)."""
    s = X.sum(axis=1).astype(int)
    n = X.shape[1]
    cand = {"paridad": s % 2, "mayoria": (s * 2 > n).astype(int),
            "AND": (s == n).astype(int), "OR": (s > 0).astype(int),
            "conteo_de_unos": s}
    for i in range(n):
        cand[f"copia_x{i}"] = X[:, i].astype(int)
    for i, j in itertools.combinations(range(n), 2):
        cand[f"x{i}_XOR_x{j}"] = (X[:, i] != X[:, j]).astype(int)
        cand[f"x{i}_AND_x{j}"] = (X[:, i] * X[:, j]).astype(int)
    return [nombre for nombre, c in cand.items() if misma_particion(c, y)]


def misma_particion(a, b):
    """True si a y b inducen la misma particion (iguales salvo renombrar clases)."""
    a, b = np.asarray(a), np.asarray(b)
    return len(set(zip(a.tolist(), b.tolist()))) == len(set(a.tolist())) == len(set(b.tolist()))
