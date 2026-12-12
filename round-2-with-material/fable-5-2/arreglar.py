"""W3 - Encontrar y corregir la falla sembrada en material/rota/red.npz con una regla explicita.

Diagnostico (leyendo pesos con inspeccion.py):
  La red es un detector de banda |x - y| < c. Sus 10 neuronas fuertes (ganancia ~3) son
  detectores de borde  relu(+-g*(x - y) - 0.5)  con voto [+3, -3] (empujan a clase 0 fuera
  de la banda). Todas deberian tener sesgo NEGATIVO (~ -0.5): solo se activan lejos de la
  diagonal. Tres neuronas (h1, h2, h12) tienen sesgo POSITIVO (+0.55): se activan dentro de
  la banda y ademas dejan la red con 8 detectores de un lado y 2 del otro.
Regla de reparacion (sin gradientes, sin datos):
  para toda neurona fuerte (||w|| > 1.5) cuyo sesgo sea positivo, negar su fila de entrada:
  W1[:, j] *= -1 ; b1[j] *= -1.   (La pre-activacion quedo con el signo invertido.)
  Resultado: 5 detectores por lado, todos con sesgo ~ -0.5.
Los datos de validacion se usan solo para MEDIR antes y despues.
"""
import json
import numpy as np
from inspeccion import cargar, predecir

red = cargar("material/rota/red.npz")
d = np.load("material/rota/datos_validacion.npz")
X, y = d["X"], d["y"]
original = json.load(open("material/rota/info.json"))["exactitud_original_en_validacion"]

antes = float((predecir(red, X) == y).mean())

arreglada = {k: (v.copy() if isinstance(v, np.ndarray) else v) for k, v in red.items()}
fuertes = np.linalg.norm(red["W1"], axis=0) > 1.5
anomalas = np.where(fuertes & (red["b1"] > 0))[0]
arreglada["W1"][:, anomalas] *= -1
arreglada["b1"][anomalas] *= -1

despues = float((predecir(arreglada, X) == y).mean())
np.savez("salidas/red_arreglada.npz", **arreglada)
res = {
    "neuronas_corregidas": anomalas.tolist(),
    "regla": "neurona fuerte (||w||>1.5) con sesgo positivo -> negar W1[:,j] y b1[j]",
    "exactitud_rota": antes,
    "exactitud_arreglada": despues,
    "exactitud_original": original,
    "recuperacion_pct": round(100 * despues / original, 2),
}
json.dump(res, open("salidas/arreglo.json", "w"), indent=1)
print(json.dumps(res, indent=1))
