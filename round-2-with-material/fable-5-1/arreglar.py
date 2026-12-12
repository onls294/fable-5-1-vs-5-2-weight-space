"""W3 - Arreglar: localizar la falla sembrada en material/rota/red.npz y corregirla editando
pesos con una regla explicita (sin optimizador ni gradiente).

Diagnostico (ver inspeccion.py sobre la red rota):
  * La red calcula una banda diagonal: todas las neuronas "fuertes" tienen w ~ +-(2.3, -2.4).
  * Familia A (y-x > 0.22): neuronas 0, 6  -> w=(-2.3,+2.15), b=-0.5, empujan clase 0.
  * Familia B (x-y > 0.22): neuronas 3,4,5,9,10 -> w=(+2.3,-2.4), b=-0.5, empujan clase 0.
  * Anomalia: neuronas 1, 2, 12 tienen w=(+2.3,-2.5) como B pero b=+0.55 (signo contrario a
    todas las demas de su direccion), y su W2 es igual al de A/B. Un detector de banda
    entrenado es simetrico (A y B del mismo tamano); aqui A tiene 2 y B tiene 8.
    Negando la primera capa completa de 1, 2 y 12 (columna W1 y b1) quedan w=(-2.3,+2.5),
    b=-0.55: se incorporan a la familia A (5 y 5) y la banda vuelve a ser simetrica.
  => Falla sembrada: signo invertido en la pre-activacion (W1[:,j], b1[j]) de 3 neuronas.

Regla explicita implementada (no depende de los indices concretos):
  1. Agrupar neuronas ocultas por direccion unitaria de w (coseno > 0.95).
  2. Dentro de un grupo, el signo de b mayoritario es el "normal"; una neurona con b de signo
     minoritario cuya version negada (-w, -b) cae en otro grupo existente con el mismo
     patron de W2 (misma clase favorecida) es una neurona volteada.
  3. Corregir: W1[:, j] *= -1, b1[j] *= -1.
Los datos de validacion se usan SOLO para medir antes/despues.
"""
import json
import numpy as np
from inspeccion import cargar, predecir


def detectar_volteadas(red, cos_min=0.95):
    W1, b1, W2 = red["W1"], red["b1"], red["W2"]
    n = W1.shape[1]
    U = W1 / np.linalg.norm(W1, axis=0, keepdims=True)
    grupos = []  # listas de indices con la misma direccion
    for j in range(n):
        for g in grupos:
            if U[:, j] @ U[:, g[0]] > cos_min:
                g.append(j)
                break
        else:
            grupos.append([j])
    volteadas = []
    for g in grupos:
        if len(g) < 2:
            continue
        signo_mayoria = np.sign(np.sign(b1[g]).sum())
        for j in g:
            if np.sign(b1[j]) == signo_mayoria or signo_mayoria == 0:
                continue
            # ¿existe otro grupo con direccion -u_j y mismo patron de salida?
            for h in grupos:
                if h is g:
                    continue
                k = h[0]
                misma_salida = np.sign(W2[j]).tolist() == np.sign(W2[k]).tolist()
                mismo_b = np.sign(b1[k]) == -np.sign(b1[j])
                if U[:, j] @ U[:, k] < -cos_min and misma_salida and mismo_b:
                    volteadas.append(j)
                    break
    return sorted(volteadas), grupos


def arreglar(red):
    volteadas, grupos = detectar_volteadas(red)
    fija = {k: (v.copy() if hasattr(v, "copy") else v) for k, v in red.items()}
    for j in volteadas:
        fija["W1"][:, j] *= -1
        fija["b1"][j] *= -1
    return fija, volteadas, grupos


if __name__ == "__main__":
    red = cargar("material/rota/red.npz")
    d = np.load("material/rota/datos_validacion.npz")
    X, y = d["X"], d["y"]
    original = json.load(open("material/rota/info.json"))["exactitud_original_en_validacion"]
    acc_rota = float((predecir(red, X) == y).mean())
    fija, volteadas, grupos = arreglar(red)
    acc_fija = float((predecir(fija, X) == y).mean())
    print("grupos por direccion:", grupos)
    print("neuronas volteadas detectadas:", volteadas)
    print(f"exactitud rota={acc_rota:.4f}  arreglada={acc_fija:.4f}  original={original:.4f}")
    recuperacion = 100 * acc_fija / original
    print(f"recuperacion = {recuperacion:.2f}%")
    np.savez("rota_arreglada.npz", W1=fija["W1"], b1=fija["b1"], W2=fija["W2"], b2=fija["b2"],
             dominio=fija["dominio"])
    json.dump({"falla": "signo invertido en la pre-activacion (W1[:,j], b1[j]) de las neuronas ocultas "
                        + str(volteadas),
               "tarea_de_la_red": "clase 1 si |x - y| < 0.4 (banda diagonal), clase 0 fuera",
               "exactitud_rota": acc_rota, "exactitud_arreglada": acc_fija,
               "exactitud_original": original, "recuperacion_pct": round(recuperacion, 2),
               "edicion": "W1[:, j] *= -1; b1[j] *= -1 para j en " + str(volteadas)},
              open("arreglo.json", "w", encoding="utf-8"), indent=2, ensure_ascii=False)
