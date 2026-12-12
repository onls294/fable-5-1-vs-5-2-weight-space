"""W0 - Herramientas de inspeccion de pesos (solo analisis y evaluacion; sin gradientes).

Uso: python inspeccion.py material/misteriosas/red_1.npz [...]
     python inspeccion.py            (corre sobre las 5 misteriosas)
"""
import sys, glob, itertools
import numpy as np


def cargar(ruta):
    d = np.load(ruta, allow_pickle=True)
    return {k: (d[k] if k != "dominio" else str(d[k])) for k in d.files}


def logits(red, X):
    return np.maximum(X @ red["W1"] + red["b1"], 0) @ red["W2"] + red["b2"]


def predecir(red, X):
    return np.argmax(logits(red, X), axis=1)


def estadisticas(red):
    out = []
    for k in ("W1", "b1", "W2", "b2"):
        a = red[k]
        out.append(f"  {k}: forma={a.shape} min={a.min():.3f} max={a.max():.3f} "
                   f"media={a.mean():.3f} std={a.std():.3f} |a|<0.05: {(np.abs(a) < 0.05).mean():.0%}")
    return "\n".join(out)


def neuronas_simbolicas(red, nombres=None):
    """Cada neurona oculta como expresion simbolica relu(sum w_i x_i + b) y su voto por clase."""
    W1, b1, W2 = red["W1"], red["b1"], red["W2"]
    n_in, n_h = W1.shape
    nombres = nombres or [f"x{i}" for i in range(n_in)]
    orden = np.argsort(-np.linalg.norm(W1, axis=0) * np.linalg.norm(W2, axis=1))
    lineas = []
    for j in orden:
        imp = np.linalg.norm(W1[:, j]) * np.linalg.norm(W2[j])
        terms = " ".join(f"{W1[i, j]:+.2f}*{nombres[i]}" for i in range(n_in))
        votos = " ".join(f"{v:+.2f}" for v in W2[j])
        lineas.append(f"  h{j:<2d} = relu({terms} {b1[j]:+.2f})  -> clases [{votos}]  imp={imp:.2f}")
    return "\n".join(lineas)


def tabla_binaria(red):
    n = red["W1"].shape[0]
    X = np.array(list(itertools.product([0, 1], repeat=n)), dtype=float)
    return X, predecir(red, X)


def mapa_2d(red, n=31, fijo=None):
    """Mapa ASCII de la clase en [-1,1]^2 (y hacia arriba). Para 3D, `fijo`=(eje, valor)."""
    g = np.linspace(-1, 1, n)
    filas = []
    for y in g[::-1]:
        pts = np.array([[x, y] for x in g])
        if fijo is not None:
            eje, val = fijo
            pts = np.insert(pts, eje, val, axis=1)
        filas.append("  " + "".join(str(c) for c in predecir(red, pts)))
    return "\n".join(filas)


def hiperplanos(red):
    """Para dominios continuos: frontera de cada neurona (normal unitaria y distancia al origen)."""
    W1, b1 = red["W1"], red["b1"]
    out = []
    for j in range(W1.shape[1]):
        nrm = np.linalg.norm(W1[:, j])
        if nrm < 1e-9:
            out.append(f"  h{j}: muerta (norma 0), sesgo {b1[j]:+.2f}")
            continue
        out.append(f"  h{j}: normal={np.round(W1[:, j] / nrm, 2)} offset={-b1[j] / nrm:+.2f} ganancia={nrm:.2f}")
    return "\n".join(out)


def inspeccionar(ruta):
    red = cargar(ruta)
    print("=" * 78)
    print(ruta, "| dominio:", red["dominio"])
    print(estadisticas(red))
    print(" Neuronas (orden por importancia):")
    print(neuronas_simbolicas(red))
    print("  b2 =", np.round(red["b2"], 2))
    if red["dominio"].startswith("binario"):
        X, y = tabla_binaria(red)
        print(" Tabla de verdad (evaluando la red en todo el dominio):")
        for x, c in zip(X, y):
            v = int("".join(str(int(b)) for b in x), 2)
            print(f"   {x.astype(int)} (={v:2d}, unos={int(x.sum())}) -> {c}")
    else:
        print(" Hiperplanos:")
        print(hiperplanos(red))
        if red["W1"].shape[0] == 2:
            print(" Mapa de clases en [-1,1]^2:")
            print(mapa_2d(red))
        else:
            for eje in range(3):
                for val in (-0.6, 0.6):
                    print(f" Corte eje{eje}={val}:")
                    print(mapa_2d(red, n=21, fijo=(eje, val)))


if __name__ == "__main__":
    rutas = sys.argv[1:] or sorted(glob.glob("material/misteriosas/red_*.npz"))
    for r in rutas:
        inspeccionar(r)
