"""Junta los archivos de las dos rondas en docs/datos.js para el tablero estático (GitHub Pages).

Uso: python construir_tablero.py
"""
import json
import os

AQUI = os.path.dirname(os.path.abspath(__file__))


def leer(*partes):
    ruta = os.path.join(AQUI, *partes)
    return open(ruta, encoding="utf-8").read() if os.path.exists(ruta) else None


def jleer(*partes):
    t = leer(*partes)
    return json.loads(t) if t else None


RONDAS = {
    "r1": {"carpeta": "ronda-1-sin-material", "id": "equipo-luis--weight-space--fable-{m}",
           "lectura": "lectura.json", "eval": "eval.json"},
    "r2": {"carpeta": "ronda-2-con-material", "id": "luis-b--weight-space--fable-{m}",
           "lectura": "lectura.json", "eval": "eval.json"},
}

datos = {}
for r, cfg in RONDAS.items():
    datos[r] = {}
    for m in ("5-1", "5-2"):
        c = cfg["carpeta"]
        datos[r][m] = {
            "resultados": jleer(c, "resultados", cfg["id"].format(m=m) + ".json"),
            "decisiones": leer(c, f"fable-{m}", "DECISIONS.md"),
            "lectura": jleer(c, f"fable-{m}", cfg["lectura"]),
            "eval": leer(c, f"fable-{m}", cfg["eval"]),
        }
datos["calificacion"] = jleer("ronda-2-con-material", "organizador", "calificacion.json")

os.makedirs(os.path.join(AQUI, "docs"), exist_ok=True)
with open(os.path.join(AQUI, "docs", "datos.js"), "w", encoding="utf-8") as fh:
    fh.write("window.DATOS = " + json.dumps(datos, ensure_ascii=False) + ";\n")
print("docs/datos.js listo")
