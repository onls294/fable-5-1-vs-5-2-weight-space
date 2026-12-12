"""Pruebas de las herramientas sobre redes escritas a mano (no hay material real).
Uso: python test_wsp.py"""
import itertools
import os
import tempfile

import numpy as np

import wsp
from escribir_paridad import pesos_paridad

X = np.array(list(itertools.product([0, 1], repeat=4)), dtype=float)
y = X.sum(axis=1).astype(int) % 2

capas = pesos_paridad()
assert wsp.exactitud(capas, X, y) == 1.0

# ida y vuelta por disco, incluyendo matrices guardadas como (salida, entrada)
d = tempfile.mkdtemp()
ruta = os.path.join(d, "r.npz")
wsp.guardar_capas(ruta, capas)
assert wsp.exactitud(wsp.cargar_capas(ruta), X, y) == 1.0
np.savez(ruta, **{"fc1.weight": capas[0][0].T[:, :], "fc1.bias": capas[0][1],
                  "fc2.weight": capas[1][0].T, "fc2.bias": capas[1][1]})
assert wsp.exactitud(wsp.cargar_capas(ruta), X, y) == 1.0

# la lectura reconoce paridad, tambien con las etiquetas de salida permutadas
Xb, yb = wsp.tabla_booleana(capas)
assert "paridad" in wsp.describir_booleana(Xb, yb)
perm = [(capas[0][0], capas[0][1]), (capas[1][0][:, ::-1], capas[1][1][::-1])]
Xp, yp = wsp.tabla_booleana(perm)
assert (yp != yb).all() and "paridad" in wsp.describir_booleana(Xp, yp)

# una red que no es paridad no se confunde
andnet = [(np.ones((4, 1)), np.array([-3.0])), (np.array([[-1.0, 1.0]]), np.array([0.5, -0.5]))]
assert wsp.describir_booleana(*wsp.tabla_booleana(andnet)) == ["AND"]

assert wsp.misma_particion([0, 0, 1, 2], [5, 5, 3, 1])
assert not wsp.misma_particion([0, 0, 1, 2], [5, 4, 3, 1])
muerta = [(np.ones((4, 2)), np.array([0.0, -9.0])), (np.ones((2, 2)), np.zeros(2))]
assert wsp.neuronas_muertas(muerta, X) == [[1]]
assert len(wsp.estadisticas(capas)) == 2 and wsp.simbolico(capas)[0].startswith("h1_0 = relu(")
print("OK")

# diagnostico: una falla sembrada por nosotros (solo para probar la herramienta)
import diagnosticar
ancha = [(np.ones((4, 8)), np.array([0., -1, -2, -3, -5, -5, -5, -5])),
         (np.vstack([capas[1][0], np.zeros((4, 2))]), capas[1][1])]
assert wsp.exactitud(ancha, X, y) == 1.0 and diagnosticar.anomalias(capas) == []
rota = [(ancha[0][0].copy(), ancha[0][1].copy()), (ancha[1][0].copy(), ancha[1][1])]
rota[0][0][:, 1] *= 40
assert wsp.exactitud(rota, X, y) < 1.0
assert any(c == 1 and "columna" in t and "[1]" in t for c, t in diagnosticar.anomalias(rota))
ab = {(c, j): a for c, j, a in diagnosticar.ablacion(rota, X, y)}
assert ab[(1, 1)] > wsp.exactitud(rota, X, y)
ruta_d = os.path.join(d, "v.npz"); np.savez(ruta_d, X=X, y=y)
wsp.guardar_capas(ruta, rota)
assert diagnosticar.main([ruta, ruta_d]) == 0
print("OK diagnostico")
