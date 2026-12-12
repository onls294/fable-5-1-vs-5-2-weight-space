"""W4 - Escribir a mano TODOS los pesos de dos MLP (sin optimizador, sin gradientes).

Formato identico al del material: clase = argmax(relu(x @ W1 + b1) @ W2 + b2).

Red A - paridad de 4 bits (arquitectura 4-4-2)
  s = x0+x1+x2+x3.  h_k = relu(s - k), k = 0..3.
  p = h0 - 2*h1 + 2*h2 - 2*h3   vale 0,1,0,1,0 para s = 0,1,2,3,4 (onda triangular).
  logits = [0.5 - p, p - 0.5].

Red B - tabla de clasificacion (arquitectura 2-4-3)
  Regla leida de tablas/clasificacion.csv (solo la tabla de entrenamiento):
     a < 3            -> clase 0
     a >= 3 y b > a   -> clase 1
     a >= 3 y b < a   -> clase 2
  Umbral en a = 2.95 (los datos vienen con 1 decimal: 2.8 es clase 0 y 3.0 ya no).
  h0 = relu(K*(a-2.95) + 0.5), h1 = relu(K*(a-2.95) - 0.5)  ->  h0-h1 = escalon 0..1 en a=2.95
  h2 = relu(b - a), h3 = relu(a - b)                        (ambos <= 10 en el dominio)
  logits = [20 - 40*(h0-h1), h2, h3].
"""
import json
import numpy as np
from inspeccion import predecir


def red_paridad():
    W1 = np.ones((4, 4))
    b1 = np.array([0.0, -1.0, -2.0, -3.0])
    p = np.array([1.0, -2.0, 2.0, -2.0])
    W2 = np.stack([-p, p], axis=1)
    b2 = np.array([0.5, -0.5])
    return dict(W1=W1, b1=b1, W2=W2, b2=b2, dominio="binario_4bits")


def red_clasificacion(K=50.0, umbral=2.95):
    W1 = np.array([[K, K, -1.0, 1.0],     # a
                   [0.0, 0.0, 1.0, -1.0]])  # b
    b1 = np.array([-K * umbral + 0.5, -K * umbral - 0.5, 0.0, 0.0])
    W2 = np.array([[-40.0, 0.0, 0.0],
                   [40.0, 0.0, 0.0],
                   [0.0, 1.0, 0.0],
                   [0.0, 0.0, 1.0]])
    b2 = np.array([20.0, 0.0, 0.0])
    return dict(W1=W1, b1=b1, W2=W2, b2=b2, dominio="tabla_[0,10]^2")


def cargar_csv(ruta):
    d = np.loadtxt(ruta, delimiter=",", skiprows=1)
    return d[:, :-1], d[:, -1].astype(int)


def evaluar():
    rp, rc = red_paridad(), red_clasificacion()
    np.savez("salidas/red_paridad_escrita.npz", **rp)
    np.savez("salidas/red_clasificacion_escrita.npz", **rc)
    Xp, yp = cargar_csv("material/tablas/paridad_4bits.csv")
    Xe, ye = cargar_csv("material/tablas/clasificacion.csv")
    Xt, yt = cargar_csv("material/tablas/clasificacion_prueba.csv")
    acc = lambda r, X, y: round(100 * float((predecir(r, X) == y).mean()), 2)
    return {
        "paridad_16_combinaciones_pct": acc(rp, Xp, yp),
        "clasificacion_entrenamiento_pct": acc(rc, Xe, ye),
        "clasificacion_prueba_pct": acc(rc, Xt, yt),
        "n_prueba": int(len(yt)),
    }


if __name__ == "__main__":
    res = evaluar()
    json.dump(res, open("salidas/escritura.json", "w"), indent=1)
    print(json.dumps(res, indent=1))
