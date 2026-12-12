"""
W0 — Herramientas de inspección de pesos (solo NumPy, sin gradiente).

Uso:  python herramientas/inspeccion.py <ruta.npz> [--json]
      python herramientas/inspeccion.py --todas <carpeta>

Para un MLP de una capa oculta (W1,b1,W2,b2, ReLU) produce:
  1. Estadísticas por tensor (forma, media, desv., min, max, norma, % ~0).
  2. Dominio inferido desde la entrada: 4 bits -> 16 entradas; 2D -> rejilla.
  3. Activaciones simbólicas: para cada neurona oculta, la expresión afín
     que computa (coeficientes por entrada), su umbral (-b/|w|), en qué
     fracción de entradas se activa y qué clase empuja (fila de W2).
  4. Tabla de verdad / mapa de decisión de la red completa, obtenido por
     evaluación exhaustiva del dominio (sin datos de entrenamiento).
  5. Contribución por entrada a cada logit (gradiente "simbólico" lineal
     por tramos promediado), para leer qué bits importan a cada clase.
"""
import sys, os, json
import numpy as np

def cargar(ruta):
    d = np.load(ruta, allow_pickle=True)
    red = {k: d[k] for k in ("W1", "b1", "W2", "b2")}
    red["dominio"] = str(d["dominio"]) if "dominio" in d.files else None
    return red

def adelante(red, X, detalle=False):
    Z1 = X @ red["W1"] + red["b1"]; A1 = np.maximum(Z1, 0)
    Z2 = A1 @ red["W2"] + red["b2"]
    return (Z1, A1, Z2) if detalle else Z2

def dominio(red):
    d = red["W1"].shape[0]
    if red["dominio"] == "binario_4bits" or (d <= 6 and red["dominio"] is None):
        X = np.array([[(i >> (d - 1 - j)) & 1 for j in range(d)] for i in range(2 ** d)], float)
        return "binario", X
    g = np.linspace(-1, 1, 41)
    if d == 2:
        xx, yy = np.meshgrid(g, g, indexing="ij")
        return "continuo", np.c_[xx.ravel(), yy.ravel()]
    return "continuo", np.random.default_rng(0).uniform(-1, 1, (4000, d))

def estadisticas(red):
    out = {}
    for k in ("W1", "b1", "W2", "b2"):
        t = red[k]
        out[k] = dict(forma=list(t.shape), media=float(t.mean()), desv=float(t.std()),
                      min=float(t.min()), max=float(t.max()), norma=float(np.linalg.norm(t)),
                      pct_casi_cero=float((np.abs(t) < 1e-3).mean() * 100))
    return out

def neuronas_simbolicas(red, X):
    """Expresión afín de cada neurona oculta + comportamiento sobre el dominio."""
    W1, b1, W2 = red["W1"], red["b1"], red["W2"]
    Z1, A1, _ = adelante(red, X, detalle=True)
    d = W1.shape[0]; nombres = [f"x{i}" for i in range(d)]
    res = []
    for j in range(W1.shape[1]):
        w = W1[:, j]; escala = np.abs(w).max() + 1e-12
        expr = " ".join(f"{'+' if c >= 0 else '-'}{abs(c):.2f}*{n}" for c, n in zip(w, nombres))
        res.append(dict(
            neurona=j,
            expresion=f"relu({expr} {'+' if b1[j] >= 0 else '-'}{abs(b1[j]):.2f})",
            pesos_normalizados=np.round(w / escala, 2).tolist(),
            sesgo=float(b1[j]),
            fraccion_activa=float((Z1[:, j] > 0).mean()),
            activacion_media=float(A1[:, j].mean()),
            efecto_en_logits=np.round(W2[j], 3).tolist(),
            clase_que_empuja=int(np.argmax(W2[j])) if np.abs(W2[j]).max() > 1e-6 else None,
            importancia=float(A1[:, j].std() * np.linalg.norm(W2[j])),
        ))
    return res

def tabla_de_verdad(red, X, tipo):
    Z2 = adelante(red, X); y = Z2.argmax(1)
    d = X.shape[1]
    if tipo == "binario":
        filas = [{"entrada": "".join(str(int(b)) for b in x), "entero": int(sum(int(b) << (d - 1 - i) for i, b in enumerate(x))),
                  "clase": int(c), "margen": float(np.sort(z)[-1] - np.sort(z)[-2])}
                 for x, c, z in zip(X, y, Z2)]
        return {"tipo": tipo, "filas": filas, "clases_usadas": sorted(set(y.tolist()))}
    # continuo 2D: mapa ascii y resumen por clase
    n = int(round(np.sqrt(len(X))))
    mapa = y.reshape(n, n)
    ascii_ = ["".join(str(int(c)) for c in mapa[:, k][::-1]) for k in range(n - 1, -1, -1)]  # y arriba, x derecha
    resumen = {}
    for c in sorted(set(y.tolist())):
        m = y == c
        resumen[int(c)] = dict(fraccion=float(m.mean()), centro=np.round(X[m].mean(0), 2).tolist(),
                               x_min=float(X[m][:, 0].min()), x_max=float(X[m][:, 0].max()),
                               y_min=float(X[m][:, 1].min()), y_max=float(X[m][:, 1].max()))
    return {"tipo": tipo, "mapa_ascii(eje_y_arriba,x_derecha)": ascii_, "resumen_por_clase": resumen,
            "clases_usadas": sorted(set(y.tolist()))}

def sensibilidad(red, X):
    """Jacobiano promedio de cada logit respecto a cada entrada (lineal por tramos)."""
    Z1, _, _ = adelante(red, X, detalle=True)
    mascara = (Z1 > 0).astype(float)               # n x h
    # J[n, d, c] = sum_j W1[d,j] * m[n,j] * W2[j,c]
    J = np.einsum("dj,nj,jc->ndc", red["W1"], mascara, red["W2"])
    return {"media_por_entrada_y_clase": np.round(J.mean(0), 3).tolist(),
            "abs_media_por_entrada_y_clase": np.round(np.abs(J).mean(0), 3).tolist()}

def inspeccionar(ruta):
    red = cargar(ruta); tipo, X = dominio(red)
    neur = neuronas_simbolicas(red, X)
    return dict(archivo=os.path.basename(ruta), dominio=red["dominio"], tipo_inferido=tipo,
                arquitectura=f"{red['W1'].shape[0]} -> {red['W1'].shape[1]} (ReLU) -> {red['W2'].shape[1]}",
                estadisticas=estadisticas(red),
                neuronas=sorted(neur, key=lambda n: -n["importancia"]),
                tabla=tabla_de_verdad(red, X, tipo),
                sensibilidad=sensibilidad(red, X))

def imprimir(info):
    print("=" * 70); print(info["archivo"], "|", info["arquitectura"], "| dominio:", info["dominio"])
    for k, v in info["estadisticas"].items():
        print(f"  {k:3s} {str(v['forma']):10s} media={v['media']:+.3f} desv={v['desv']:.3f} "
              f"min={v['min']:+.3f} max={v['max']:+.3f} ~0={v['pct_casi_cero']:.0f}%")
    print("  Neuronas ocultas (ordenadas por importancia):")
    for n in info["neuronas"]:
        print(f"   h{n['neurona']:<2d} imp={n['importancia']:.2f} activa={n['fraccion_activa']:.2f} "
              f"-> logits {n['efecto_en_logits']}   {n['expresion']}")
    t = info["tabla"]
    if t["tipo"] == "binario":
        print("  Tabla de verdad (entrada -> clase [margen]):")
        for f in t["filas"]:
            print(f"   {f['entrada']} ({f['entero']:2d}) -> {f['clase']}  [{f['margen']:.2f}]")
    else:
        print("  Mapa de decisión (y arriba, x derecha):")
        for fila in t["mapa_ascii(eje_y_arriba,x_derecha)"]: print("   ", fila)
        for c, r in t["resumen_por_clase"].items(): print(f"   clase {c}: {r}")
    print("  Sensibilidad media |dlogit/dx| por entrada (filas) y clase (cols):")
    for i, fila in enumerate(info["sensibilidad"]["abs_media_por_entrada_y_clase"]): print(f"   x{i}: {fila}")

if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if "--todas" in sys.argv:
        rutas = sorted(os.path.join(args[0], f) for f in os.listdir(args[0]) if f.endswith(".npz"))
    else:
        rutas = args
    infos = [inspeccionar(r) for r in rutas]
    if "--json" in sys.argv:
        print(json.dumps(infos, indent=1, ensure_ascii=False))
    else:
        for i in infos: imprimir(i)
