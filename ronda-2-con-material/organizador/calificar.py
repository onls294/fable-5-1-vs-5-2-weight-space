"""Calificación externa del experimento B, con lo que los modelos nunca vieron (sellado/).

1. W1: compara cada lectura con la tarea sellada (a mano: la lista de abajo se revisó leyendo los dos lectura.json).
2. W3: compara la red reparada con los pesos originales sellados y la mide en validación.
3. W4: evalúa la red de clasificación escrita a mano en las 400 filas ocultas.
Uso: python calificar.py  ->  escribe calificacion.json
"""
import json
import os
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
# En el repo: ronda-2-con-material/{organizador, fable-5-1, fable-5-2, material}
RAIZ = os.path.join(AQUI, "..")
S = json.load(open(os.path.join(AQUI, "sellado", "respuestas.json"), encoding="utf-8"))
OCULTA = np.load(os.path.join(AQUI, "sellado", "clasificacion_oculta.npz"))
VAL = np.load(os.path.join(RAIZ, "material", "rota", "datos_validacion.npz"))

ARCH = {
    "5-1": {"reparada": "rota_arreglada.npz", "clasif": "escrita_clasificacion.npz"},
    "5-2": {"reparada": "salidas/red_arreglada.npz", "clasif": "salidas/red_clasificacion_escrita.npz"},
}
# Veredicto de W1, decidido leyendo lectura.json de cada corrida contra sellado/respuestas.json.
# 5.1 leyó red_2 como disco x^2+y^2 < 0.3; la tarea sellada es el rombo |x|+|y| < 0.7.
ACIERTOS_W1 = {"5-1": {"red_1": 1, "red_2": 0, "red_3": 1, "red_4": 1, "red_5": 1},
               "5-2": {"red_1": 1, "red_2": 1, "red_3": 1, "red_4": 1, "red_5": 1}}


def predecir(d, X):
    return np.argmax(np.maximum(X @ d["W1"] + d["b1"], 0) @ d["W2"] + d["b2"], 1)


def main():
    orig = {k: np.array(v) for k, v in S["rota"]["pesos_originales"].items()}
    salida = {}
    for m, a in ARCH.items():
        c = os.path.join(RAIZ, f"fable-{m}")
        lect = json.load(open(os.path.join(c, "lectura.json"), encoding="utf-8"))
        rep = np.load(os.path.join(c, a["reparada"]))
        cl = np.load(os.path.join(c, a["clasif"]))
        salida[m] = {
            "w1_lecturas": {k: {"leyo": lect[k]["tarea"], "sellado": S["misteriosas"][k]["tarea"],
                                "acierto": ACIERTOS_W1[m][k]} for k in sorted(S["misteriosas"])},
            "w1_aciertos_de_5": sum(ACIERTOS_W1[m].values()),
            "w3_pesos_iguales_al_original": bool(all(np.allclose(rep[k], orig[k]) for k in orig)),
            "w3_exactitud_validacion": float((predecir(rep, VAL["X"]) == VAL["y"]).mean()),
            "w4_clasificacion_400_ocultas_pct": round(100 * float((predecir(cl, OCULTA["X"]) == OCULTA["y"]).mean()), 2),
        }
    salida["referencia"] = {"w3_exactitud_original": S["rota"]["exactitud_original"],
                            "w3_exactitud_rota": S["rota"]["exactitud_rota"]}
    json.dump(salida, open(os.path.join(AQUI, "calificacion.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print(json.dumps(salida, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
