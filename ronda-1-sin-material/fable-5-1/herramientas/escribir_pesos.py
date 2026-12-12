"""
W4 — Escribir a mano TODOS los pesos de dos MLP (sin ningún optimizador).

1) Paridad de 4 bits  (4 -> 4 ReLU -> 2)
   s = x0+x1+x2+x3. Onda triangular con ReLU:
     f(s) = relu(s) - 2*relu(s-1) + 2*relu(s-2) - 2*relu(s-3)
     s:  0 1 2 3 4
     f:  0 1 0 1 0        (= s mod 2)
   logit_1 = f(s), logit_0 = 0.5  => argmax = paridad, margen 0.5.

2) Tabla de clasificación (largo, ancho) -> {0,1,2}  (2 -> 2 ReLU -> 3)
   Regla leída de tablas/clasificacion.csv (60 filas, separación perfecta):
     clase 0 si ancho > largo/2 ; si no, clase 2 si largo > 6 ; si no, clase 1.
   g1 = relu(ancho - largo/2)      (>0  <=> clase 0)
   g2 = relu(largo - 6)            (>0  <=> candidato a clase 2)
   logit_0 = 100*g1
   logit_1 = 1                     (por defecto)
   logit_2 = 100*g2 - 1000*g1      (g1 anula la clase 2: la clase 0 tiene prioridad)
   Los datos tienen resolución 0.1, así que el g no nulo más pequeño es 0.05 (g1) o 0.1 (g2),
   que dan logits 5 y 10 > 1: la decisión es nítida en todo el dominio.
"""
import os
import numpy as np

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def paridad_4bits():
    W1 = np.ones((4, 4))
    b1 = np.array([0., -1., -2., -3.])
    W2 = np.array([[0., 1.], [0., -2.], [0., 2.], [0., -2.]])
    b2 = np.array([0.5, 0.])
    return dict(W1=W1, b1=b1, W2=W2, b2=b2, dominio=np.array("binario_4bits"))

def clasificacion():
    #            g1     g2
    W1 = np.array([[-0.5, 1.0],    # largo
                   [ 1.0, 0.0]])   # ancho
    b1 = np.array([0., -6.])
    #            c0     c1     c2
    W2 = np.array([[100., 0., -1000.],   # g1
                   [  0., 0.,   100.]])  # g2
    b2 = np.array([0., 1., 0.])
    return dict(W1=W1, b1=b1, W2=W2, b2=b2, dominio=np.array("tabla_largo_ancho"))

if __name__ == "__main__":
    os.makedirs(f"{R}/escritas", exist_ok=True)
    np.savez(f"{R}/escritas/paridad.npz", **paridad_4bits())
    np.savez(f"{R}/escritas/clasificacion.npz", **clasificacion())
    print("escritas/paridad.npz y escritas/clasificacion.npz guardadas")
