"""W3 (preparacion) - Diagnostico de una red con falla sembrada.
Uso: python diagnosticar.py red.npz [datos_validacion.npz]

Solo analiza: senala pesos anomalos y mide cuanto cambia la exactitud al apagar
cada neurona. No repara nada ni busca pesos; la correccion se escribe a mano.
"""
import sys

import numpy as np

import wsp


def _atipicos(v, umbral=3.5):
    """Indices atipicos por z robusto (mediana / MAD)."""
    v = np.asarray(v, dtype=float)
    med = np.median(v)
    mad = np.median(np.abs(v - med))
    if mad == 0:
        # sin dispersion (redes escritas a mano): solo desvios grandes respecto a la mediana
        return np.where(np.abs(v - med) > 2 * max(abs(med), 1e-9))[0].tolist()
    return np.where(0.6745 * np.abs(v - med) / mad > umbral)[0].tolist()


def anomalias(capas):
    """Lista de (capa, descripcion) con rarezas estructurales de los pesos."""
    hallazgos = []
    for i, (W, b) in enumerate(capas, start=1):
        if not np.isfinite(W).all() or not np.isfinite(b).all():
            hallazgos.append((i, "valores no finitos (NaN/inf)"))
        ent, sal = np.linalg.norm(W, axis=1), np.linalg.norm(W, axis=0)
        for nombre, v in (("norma de entrada (fila)", ent), ("norma de neurona (columna)", sal),
                          ("sesgo", b)):
            ceros = np.where(v == 0)[0].tolist() if nombre != "sesgo" else []
            if ceros and len(ceros) < len(v):
                hallazgos.append((i, f"{nombre} exactamente cero en indices {ceros}"))
            at = [j for j in _atipicos(v) if j not in ceros]
            if at:
                hallazgos.append((i, f"{nombre} atipica en indices {at}: "
                                     f"{np.round(v[at], 3).tolist()} (mediana {np.median(v):.3f})"))
        j, k = np.unravel_index(np.abs(W).argmax(), W.shape)
        resto = np.delete(np.abs(W).ravel(), np.abs(W).argmax())
        if resto.size and resto.max() > 0 and np.abs(W[j, k]) > 5 * resto.max():
            hallazgos.append((i, f"peso aislado W[{j},{k}]={W[j, k]:.3f}, >5x el siguiente mayor"))
    return hallazgos


def ablacion(capas, X, y):
    """Por neurona oculta: exactitud al poner en cero su salida."""
    filas = []
    for i in range(len(capas) - 1):
        for j in range(capas[i][0].shape[1]):
            mod = [(W.copy(), b.copy()) for W, b in capas]
            mod[i + 1][0][j, :] = 0
            filas.append((i + 1, j, wsp.exactitud(mod, X, y)))
    return filas


def cargar_datos(ruta):
    d = np.load(ruta, allow_pickle=False)
    X = next(d[k] for k in d.files if d[k].ndim == 2)
    y = next(d[k] for k in d.files if d[k].ndim == 1)
    return np.asarray(X, dtype=float), np.asarray(y).astype(int)


def main(argv):
    if not argv:
        print(__doc__)
        return 2
    capas = wsp.cargar_capas(argv[0])
    print("anomalias estructurales:")
    for capa, txt in anomalias(capas) or [("-", "ninguna")]:
        print(f"  capa {capa}: {txt}")
    if len(argv) > 1:
        X, y = cargar_datos(argv[1])
        pred = wsp.predecir(capas, X)
        base = float((pred == y).mean())
        print(f"exactitud en validacion: {base:.4f}  (n={len(y)})")
        for c in np.unique(y):
            print(f"  clase {c}: recall={float((pred[y == c] == c).mean()):.3f} "
                  f"predicha {int((pred == c).sum())} veces, real {int((y == c).sum())}")
        print("neuronas muertas en validacion:", wsp.neuronas_muertas(capas, X))
        print("ablacion (exactitud al apagar cada neurona; si SUBE, esa neurona esta danando):")
        for capa, j, acc in ablacion(capas, X, y):
            print(f"  h{capa}_{j}: {acc:.4f} ({acc - base:+.4f})")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
