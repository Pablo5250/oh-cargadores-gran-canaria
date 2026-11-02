"""Datos del problema y funciones objetivo.

Notación (la misma que en la formulación):
  I  secciones censales (582), w_i su población
  J  candidatos (294)
  t_ij minutos en coche de la sección i al candidato j
  p  número de cargadores a abrir

Una solución es la lista de los p candidatos abiertos (índices de columna de t).
Cada sección usa el cargador abierto más cercano.

  p-mediana:          minimizar  sum_i w_i * min_{j abierto} t_ij
  cobertura máxima:   maximizar  sum_i w_i * [min_{j abierto} t_ij <= T]
"""

from pathlib import Path

import numpy as np
import pandas as pd

PROCESSED = Path(__file__).resolve().parents[1] / "data" / "processed"


def cargar_datos():
    """Devuelve (w, t, secciones, candidatos):
    w: población de cada sección (vector de 582)
    t: matriz de tiempos en minutos (582 x 294)"""
    t = pd.read_csv(PROCESSED / "matriz_tiempos.csv", index_col="CUSEC", dtype={"CUSEC": str})
    secciones = pd.read_csv(PROCESSED / "secciones_gc.csv", dtype={"CUSEC": str}).set_index("CUSEC").loc[t.index]
    candidatos = pd.read_csv(PROCESSED / "candidatos.csv").set_index("id_candidato").loc[t.columns.astype(int)]
    return secciones["poblacion"].to_numpy(float), t.to_numpy(), secciones, candidatos


def tiempo_al_mas_cercano(t, abiertos):
    """Minutos de cada sección a su cargador abierto más cercano."""
    return t[:, list(abiertos)].min(axis=1)


def coste_pmediana(w, t, abiertos):
    """Objetivo de la p-mediana dividido por la población: tiempo medio por habitante (min)."""
    return float(w @ tiempo_al_mas_cercano(t, abiertos) / w.sum())


def cobertura(w, t, abiertos, umbral_min):
    """Fracción de la población con un cargador abierto a <= umbral_min minutos."""
    return float(w[tiempo_al_mas_cercano(t, abiertos) <= umbral_min].sum() / w.sum())
