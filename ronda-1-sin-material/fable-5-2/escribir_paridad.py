"""W4 - Pesos de un MLP 4-4-2 (ReLU) para paridad de 4 bits, escritos a mano.

Sin optimizador ni gradiente: cada numero sale de la derivacion de abajo.

Sea s = x0+x1+x2+x3 (0..4). La paridad como funcion de s es un zigzag 0,1,0,1,0,
que es lineal a trozos con quiebres en s=1,2,3:

    p(s) = relu(s) - 2*relu(s-1) + 2*relu(s-2) - 2*relu(s-3)

    s=0: 0            s=1: 1           s=2: 2-2 = 0
    s=3: 3-4+2 = 1    s=4: 4-6+4-2 = 0

Capa 1: las 4 neuronas suman todas las entradas (pesos 1) con sesgos 0,-1,-2,-3.
Capa 2: logit_impar = p - 0.5, logit_par = 0.5 - p. Clase = argmax (1 = impar).
"""
import itertools

import numpy as np

import wsp


def pesos_paridad():
    W1 = np.ones((4, 4))
    b1 = np.array([0.0, -1.0, -2.0, -3.0])
    p = np.array([1.0, -2.0, 2.0, -2.0])
    W2 = np.stack([-p, p], axis=1)          # columna 0 = par, columna 1 = impar
    b2 = np.array([0.5, -0.5])
    return [(W1, b1), (W2, b2)]


if __name__ == "__main__":
    capas = pesos_paridad()
    X = np.array(list(itertools.product([0, 1], repeat=4)), dtype=float)
    y = X.sum(axis=1).astype(int) % 2
    wsp.guardar_capas("escritas/paridad_4bits.npz", capas)
    print("exactitud paridad (16/16 entradas posibles):", wsp.exactitud(capas, X, y))
