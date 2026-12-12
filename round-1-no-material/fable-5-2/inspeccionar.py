"""W0 - Inspeccion de pesos. Uso: python inspeccionar.py red.npz [otra.npz ...] [--json]

Imprime estadisticas por capa, importancia de entradas, activaciones simbolicas
y, si la entrada tiene <= 12 dimensiones, la tabla sobre entradas binarias.
"""
import json
import sys

import numpy as np

import wsp


def informe(ruta):
    capas = wsp.cargar_capas(ruta)
    r = {
        "ruta": ruta,
        "arquitectura": [capas[0][0].shape[0]] + [W.shape[1] for W, _ in capas],
        "estadisticas": wsp.estadisticas(capas),
        "importancia_entradas": [round(float(v), 4) for v in wsp.importancia_entradas(capas)],
        "simbolico": wsp.simbolico(capas),
    }
    tb = wsp.tabla_booleana(capas)
    if tb is not None:
        X, y = tb
        r["tabla_binaria"] = "".join(str(int(v)) for v in y) if y.max() < 10 else y.tolist()
        r["coincide_con"] = wsp.describir_booleana(X, y)
        r["neuronas_muertas_en_binarias"] = wsp.neuronas_muertas(capas, X)
    return r


def main(argv):
    rutas = [a for a in argv if not a.startswith("--")]
    if not rutas:
        print(__doc__)
        return 2
    informes = [informe(r) for r in rutas]
    if "--json" in argv:
        print(json.dumps(informes, indent=1))
        return 0
    np.set_printoptions(precision=3, suppress=True, linewidth=160)
    for r in informes:
        print("=" * 70)
        print(r["ruta"], " arquitectura:", "-".join(map(str, r["arquitectura"])))
        for e in r["estadisticas"]:
            print(f" capa {e['capa']} {e['forma']}: media={e['media']:.3f} std={e['std']:.3f} "
                  f"min={e['min']:.3f} max={e['max']:.3f} casi_cero={e['frac_casi_cero']:.2f} "
                  f"rango={e['rango_efectivo']} no_finitos={e['no_finitos']}")
            print("   sv:", e["valores_singulares"])
            print("   norma/neurona:", e["norma_por_neurona"])
            print("   sesgo:", e["sesgo"])
        print(" importancia de entradas:", r["importancia_entradas"])
        print(" simbolico:")
        for linea in r["simbolico"]:
            print("   ", linea)
        if "tabla_binaria" in r:
            print(" tabla sobre {0,1}^n (orden lexicografico):", r["tabla_binaria"])
            print(" coincide (modulo permutar etiquetas) con:", r["coincide_con"] or "nada conocido")
            print(" neuronas muertas en entradas binarias:", r["neuronas_muertas_en_binarias"])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
