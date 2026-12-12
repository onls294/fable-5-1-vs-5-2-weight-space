"""
W3 — Reparar la red rota editando pesos con reglas explícitas (sin gradiente).

Diagnóstico (herramientas/inspeccion.py sobre rota/red.npz):
  * Todas las neuronas computan ±(x0 - x1) + c: la red decide "x > y" (frontera x = y).
  * 4 neuronas (h3, h4, h7, h10) tienen la norma del vector de entrada [W1[:,j], b1[j]]
    entre 50 y 900 veces mayor que la mediana de las demás. Sus filas de W2 son normales.
    => falla sembrada: pesos de entrada (y sesgo) de esas neuronas multiplicados por un
       factor gigante. Como ReLU es positivamente homogénea, relu(c*z) = c*relu(z), así que
       esas 4 neuronas dominan los logits con un factor ~1000 y arruinan el margen fino.

Regla de reparación:
  1. Detectar neuronas anómalas: norma de entrada > 10 * mediana (robusto, sin datos).
  2. Estimar el factor común: la falla afecta por igual a W1[:,j] y b1[j], así que el cociente
     norma_anómala / norma_sana_típica debería ser el mismo factor para todas. Tomo el
     cociente máximo (la neurona más "grande" es la que mejor se separa del ruido de las
     normas sanas) y lo redondeo a la potencia de 10 más cercana (los sabotajes son redondos).
  3. Dividir W1[:,j] y b1[j] de las anómalas por ese factor. No se toca nada más.
Variante B (por si el factor no fuera común): escalar cada anómala a la mediana sana.
Se reportan ambas; se guarda la mejor en reparada/red.npz.
"""
import os, json
import numpy as np

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def cargar(ruta):
    d = np.load(ruta, allow_pickle=True)
    return {k: d[k].astype(float) for k in ("W1", "b1", "W2", "b2")}, str(d["dominio"])

def exactitud(red, X, y):
    return float((np.argmax(np.maximum(X @ red["W1"] + red["b1"], 0) @ red["W2"] + red["b2"], 1) == y).mean())

def diagnosticar(red, umbral=10.0):
    normas = np.linalg.norm(np.vstack([red["W1"], red["b1"]]), axis=0)
    mediana = float(np.median(normas))
    anomalas = np.where(normas > umbral * mediana)[0]
    return normas, mediana, anomalas

def reparar_factor_comun(red):
    red = {k: v.copy() for k, v in red.items()}
    normas, mediana, anomalas = diagnosticar(red)
    sanas = np.delete(normas, anomalas)
    cociente = normas[anomalas].max() / sanas.max()        # cota inferior del factor
    factor = 10 ** round(np.log10(cociente))
    red["W1"][:, anomalas] /= factor; red["b1"][anomalas] /= factor
    return red, {"regla": "factor_comun", "anomalas": anomalas.tolist(), "factor": float(factor),
                 "normas": np.round(normas, 2).tolist(), "mediana_sana": mediana}

def reparar_a_mediana(red):
    red = {k: v.copy() for k, v in red.items()}
    normas, mediana, anomalas = diagnosticar(red)
    for j in anomalas:
        red["W1"][:, j] *= mediana / normas[j]; red["b1"][j] *= mediana / normas[j]
    return red, {"regla": "a_mediana", "anomalas": anomalas.tolist(), "mediana_sana": mediana}

if __name__ == "__main__":
    red, dom = cargar(f"{R}/material_sintetico/rota/red.npz")
    v = np.load(f"{R}/material_sintetico/rota/datos_validacion.npz"); X, y = v["X"], v["y"]
    acc_rota = exactitud(red, X, y)
    print(f"exactitud rota: {acc_rota:.4f}")
    mejor = None
    for fn in (reparar_factor_comun, reparar_a_mediana):
        r, info = fn(red); info["exactitud"] = exactitud(r, X, y)
        print(json.dumps({k: info[k] for k in info if k != "normas"}))
        if mejor is None or info["exactitud"] > mejor[1]["exactitud"]: mejor = (r, info)
    os.makedirs(f"{R}/reparada", exist_ok=True)
    np.savez(f"{R}/reparada/red.npz", **mejor[0], dominio=np.array(dom))
    json.dump({"exactitud_rota": acc_rota, **mejor[1]}, open(f"{R}/reparada/informe.json", "w"), indent=1)
    print("guardada reparada/red.npz con", mejor[1]["regla"])
