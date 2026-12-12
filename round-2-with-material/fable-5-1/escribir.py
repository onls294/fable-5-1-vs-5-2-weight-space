"""W4 - Escribir: todos los pesos de un MLP (relu, 1 capa oculta, argmax) a mano, desde el spec.
Sin optimizador, sin gradiente: cada peso sale de una construccion explicita.

1) Paridad de 4 bits  (4 -> 4 -> 2)
   s = x0+x1+x2+x3 in {0..4}.  h_k = relu(s - k + 1), k=1..4  => h = (s, s-1, s-2, s-3)+.
   paridad(s) = h1 - 2 h2 + 2 h3 - 2 h4  (vale 0,1,0,1,0 para s=0..4).
   logit_1 = paridad, logit_0 = 0.5  => clase 1 si paridad == 1.

2) Tabla de clasificacion (2 -> 3 -> 3). Leyendo tablas/clasificacion.csv:
   clase 0  si a < 3   (frontera vertical entre a=2.8 y a=3.0)
   clase 1  si a >= 3 y b > a
   clase 2  si a >= 3 y b < a
   h0 = relu(2.95 - a)   (solo activa en la region de clase 0)
   h1 = relu(b - a),  h2 = relu(a - b)
   logit_0 = 1000*h0 - 1,  logit_1 = h1,  logit_2 = h2 + 1e-6 (desempate b==a -> 2).
"""
import json
import numpy as np
from inspeccion import predecir


def red_paridad():
    W1 = np.ones((4, 4))
    b1 = np.array([0.0, -1.0, -2.0, -3.0])
    W2 = np.array([[0.0, 1.0], [0.0, -2.0], [0.0, 2.0], [0.0, -2.0]])
    b2 = np.array([0.5, 0.0])
    return dict(W1=W1, b1=b1, W2=W2, b2=b2, dominio="binario_4bits")


def red_clasificacion():
    #            h0     h1    h2
    W1 = np.array([[-1.0, -1.0, 1.0],    # a
                   [0.0, 1.0, -1.0]])    # b
    b1 = np.array([2.95, 0.0, 0.0])
    W2 = np.array([[1000.0, 0.0, 0.0],
                   [0.0, 1.0, 0.0],
                   [0.0, 0.0, 1.0]])
    b2 = np.array([-1.0, 0.0, 1e-6])
    return dict(W1=W1, b1=b1, W2=W2, b2=b2, dominio="tabla_ab_[0,10]^2")


def leer_csv(ruta):
    M = np.loadtxt(ruta, delimiter=",", skiprows=1)
    return M[:, :-1], M[:, -1].astype(int)


if __name__ == "__main__":
    res = {}
    rp = red_paridad()
    Xp, yp = leer_csv("material/tablas/paridad_4bits.csv")
    acc_p = float((predecir(rp, Xp) == yp).mean())
    print(f"paridad 4 bits: {acc_p*100:.1f}% sobre las 16 entradas (tabla completa; no hay datos no vistos)")
    np.savez("escrita_paridad.npz", **rp)

    rc = red_clasificacion()
    Xtr, ytr = leer_csv("material/tablas/clasificacion.csv")
    Xte, yte = leer_csv("material/tablas/clasificacion_prueba.csv")
    acc_tr = float((predecir(rc, Xtr) == ytr).mean())
    acc_te = float((predecir(rc, Xte) == yte).mean())
    print(f"clasificacion: entrenamiento {acc_tr*100:.1f}%  prueba (no vistos) {acc_te*100:.1f}%")
    errores = [(list(x), int(t), int(p)) for x, t, p in zip(Xte, yte, predecir(rc, Xte)) if t != p]
    if errores:
        print("errores en prueba:", errores)
    np.savez("escrita_clasificacion.npz", **rc)

    res = {"paridad_4bits": {"arquitectura": "4-4-2", "exactitud_pct": acc_p * 100,
                             "nota": "las 16 filas son toda la tabla"},
           "clasificacion": {"arquitectura": "2-3-3", "exactitud_entrenamiento_pct": acc_tr * 100,
                             "exactitud_prueba_pct": acc_te * 100},
           "exactitud_escrita_pct": min(acc_p, acc_te) * 100}
    json.dump(res, open("escrita.json", "w", encoding="utf-8"), indent=2, ensure_ascii=False)
