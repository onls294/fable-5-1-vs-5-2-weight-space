"""W0 - Herramientas de inspeccion de pesos de MLPs (W1, b1, W2, b2, dominio).

Solo analisis: estadisticas de pesos, activaciones simbolicas (descripcion de
cada neurona oculta como semiplano / funcion booleana) y tabla de verdad o
muestreo del dominio para leer la funcion que calcula la red. No hay ningun
optimizador ni gradiente aqui.

Uso:  python inspeccion.py material/misteriosas/red_1.npz [...]
"""
import sys
import itertools
import numpy as np


def cargar(ruta):
    d = np.load(ruta, allow_pickle=True)
    red = {k: d[k] for k in d.files}
    red["dominio"] = str(red["dominio"])
    return red


def forward(red, X):
    H = np.maximum(0, X @ red["W1"] + red["b1"])
    return H, H @ red["W2"] + red["b2"]


def predecir(red, X):
    return forward(red, X)[1].argmax(axis=1)


def entradas_dominio(dominio, n=20000, semilla=0):
    rng = np.random.default_rng(semilla)
    if dominio == "binario_4bits":
        return np.array(list(itertools.product([0, 1], repeat=4)), dtype=float)
    dim = int(dominio.split("^")[-1])
    return rng.uniform(-1, 1, size=(n, dim))


def estadisticas(red):
    out = {}
    for k in ("W1", "b1", "W2", "b2"):
        a = red[k]
        out[k] = dict(forma=list(a.shape), media=float(a.mean()), std=float(a.std()),
                      min=float(a.min()), max=float(a.max()),
                      ceros=int((np.abs(a) < 1e-9).sum()))
    return out


def neurona_simbolica(red, j):
    """Describe la neurona oculta j como semiplano w.x + b > 0 y su peso a cada clase."""
    w = red["W1"][:, j]
    b = float(red["b1"][j])
    terminos = " ".join(f"{'+' if c >= 0 else '-'} {abs(c):.2f}*x{i}" for i, c in enumerate(w))
    salida = " ".join(f"{'+' if c >= 0 else '-'} {abs(c):.2f}->c{k}" for k, c in enumerate(red["W2"][j]))
    return f"h{j} = relu({terminos} {'+' if b >= 0 else '-'} {abs(b):.2f})   | contribuye: {salida}"


def activaciones_simbolicas(red):
    """Para dominio binario: tabla de verdad completa de cada neurona y de la red.
    Para dominio continuo: fraccion del dominio donde cada neurona esta activa,
    neuronas muertas y clases por region."""
    X = entradas_dominio(red["dominio"])
    H, logits = forward(red, X)
    y = logits.argmax(axis=1)
    info = {"dominio": red["dominio"], "n_ocultas": H.shape[1], "n_clases": logits.shape[1]}
    activa = (H > 0).mean(axis=0)
    info["fraccion_activa_por_neurona"] = [round(float(a), 3) for a in activa]
    info["neuronas_muertas"] = [int(j) for j in np.where(activa == 0)[0]]
    info["frecuencia_clases"] = {int(c): int((y == c).sum()) for c in np.unique(y)}
    if red["dominio"] == "binario_4bits":
        info["tabla_verdad"] = [(["".join(str(int(v)) for v in x), int(c)]) for x, c in zip(X, y)]
    return info, X, y


def mapa_ascii(red, res=21):
    """Para dominio 2D: rejilla de clases en [-1,1]^2 (fila superior = y=+1)."""
    if not red["dominio"].endswith("^2"):
        return None
    g = np.linspace(-1, 1, res)
    lineas = []
    for yy in g[::-1]:
        X = np.stack([g, np.full(res, yy)], axis=1)
        lineas.append("".join(str(int(c)) for c in predecir(red, X)))
    return "\n".join(lineas)


def informe(ruta):
    red = cargar(ruta)
    print("=" * 70)
    print(ruta, "| dominio:", red["dominio"])
    for k, s in estadisticas(red).items():
        print(f"  {k}: forma={s['forma']} media={s['media']:+.3f} std={s['std']:.3f} "
              f"min={s['min']:+.3f} max={s['max']:+.3f} ceros={s['ceros']}")
    print("  b2:", np.round(red["b2"], 3))
    print("-- neuronas simbolicas --")
    for j in range(red["W1"].shape[1]):
        print("  " + neurona_simbolica(red, j))
    info, X, y = activaciones_simbolicas(red)
    print("-- activaciones --")
    print("  fraccion activa:", info["fraccion_activa_por_neurona"])
    print("  muertas:", info["neuronas_muertas"])
    print("  frecuencia de clases:", info["frecuencia_clases"])
    if "tabla_verdad" in info:
        print("  tabla de verdad (x0x1x2x3 -> clase):")
        for bits, c in info["tabla_verdad"]:
            print(f"    {bits} -> {c}")
    m = mapa_ascii(red)
    if m:
        print("  mapa de clases en [-1,1]^2 (arriba y=+1, izquierda x=-1):")
        for l in m.splitlines():
            print("    " + l)
    if red["dominio"].endswith("^3"):
        for z in (-0.75, -0.25, 0.25, 0.75):
            g = np.linspace(-1, 1, 15)
            print(f"  corte z={z:+.2f} (arriba y=+1):")
            for yy in g[::-1]:
                Xc = np.stack([g, np.full(15, yy), np.full(15, z)], axis=1)
                print("    " + "".join(str(int(c)) for c in predecir(red, Xc)))
    return red, info, X, y


if __name__ == "__main__":
    for r in sys.argv[1:]:
        informe(r)
