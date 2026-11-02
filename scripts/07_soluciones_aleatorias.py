"""Primera prueba de las funciones objetivo: soluciones al azar.

Sirve para (1) comprobar que src/modelo.py funciona y (2) tener una línea base:
cualquier método de optimización tendrá que hacerlo mejor que elegir los p
cargadores al azar.
"""

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.modelo import cargar_datos, coste_pmediana, cobertura  # noqa: E402

N_PRUEBAS = 1000
SEMILLA = 42
UMBRAL_MIN = 10

w, t, secciones, candidatos = cargar_datos()
poblacion = f"{int(w.sum()):,}".replace(",", ".")
print(f"Secciones: {len(w)}, candidatos: {t.shape[1]}, población: {poblacion}")
print(f"Cota inferior (todos los candidatos abiertos): "
      f"{coste_pmediana(w, t, range(t.shape[1])):.2f} min de media, "
      f"{cobertura(w, t, range(t.shape[1]), UMBRAL_MIN):.1%} cubierto a {UMBRAL_MIN} min\n")

rng = np.random.default_rng(SEMILLA)
for p in (5, 10, 20, 30):
    costes, coberturas = [], []
    for _ in range(N_PRUEBAS):
        abiertos = rng.choice(t.shape[1], size=p, replace=False)
        costes.append(coste_pmediana(w, t, abiertos))
        coberturas.append(cobertura(w, t, abiertos, UMBRAL_MIN))
    costes, coberturas = np.array(costes), np.array(coberturas)
    print(f"p = {p:2d} | tiempo medio: mejor {costes.min():5.2f}, mediana {np.median(costes):5.2f}, "
          f"peor {costes.max():5.2f} min | cobertura {UMBRAL_MIN} min: mejor {coberturas.max():.1%}, "
          f"mediana {np.median(coberturas):.1%}")
