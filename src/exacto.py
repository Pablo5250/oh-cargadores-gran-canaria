"""Solución exacta de la p-mediana por programación lineal entera (PuLP + HiGHS).

Formulación (la de src/modelo.py):
  min  (1/W) * sum_i sum_j w_i t_ij x_ij          W = población total
  s.a. sum_j x_ij = 1             para cada sección i   (cada sección usa un cargador)
       x_ij <= y_j                para cada i, j        (solo cargadores abiertos)
       sum_j y_j = p                                    (se abren exactamente p)
       x_ij, y_j en {0, 1}

El solver la resuelve por ramificación y acotación y garantiza el óptimo
(o, si se agota el tiempo, da la mejor solución encontrada y su gap).
"""

import time

import numpy as np
import pulp

from src.modelo import coste_pmediana


def pmediana_exacta(w, t, p, limite_s=900, mostrar=False):
    """Devuelve dict(abiertos, coste, estado, gap_solver, tiempo_s).
    coste = tiempo medio por habitante (min), recalculado con coste_pmediana."""
    n, m = t.shape
    W = w.sum()
    inicio = time.time()

    modelo = pulp.LpProblem("p_mediana", pulp.LpMinimize)
    # En PuLP 4 las variables se crean desde el propio problema.
    y = modelo.add_variable_matrix("y", range(m), cat="Binary")
    # x_ij se puede declarar continua en [0, 1]: con y binaria, en el óptimo cada
    # sección va entera a su cargador abierto más cercano. Así el solver va más rápido
    # sin cambiar la solución (resultado conocido de la p-mediana).
    x = modelo.add_variable_matrix("x", (range(n), range(m)), lowBound=0, upBound=1)

    modelo += pulp.lpSum((w[i] * t[i, j] / W) * x[i][j] for i in range(n) for j in range(m))
    for i in range(n):
        modelo += pulp.lpSum(x[i]) == 1
        for j in range(m):
            modelo += x[i][j] <= y[j]
    modelo += pulp.lpSum(y) == p

    # En PuLP 4, solve() devuelve el estado, el objetivo y la mejor cota inferior.
    stats = modelo.solve(pulp.HiGHS(msg=mostrar, timeLimit=limite_s))

    abiertos = [j for j in range(m) if y[j].value() > 0.5]
    gap = None
    if stats.best_bound is not None and stats.objective:
        gap = (stats.objective - stats.best_bound) / abs(stats.objective)
    return {
        "abiertos": abiertos,
        "coste": coste_pmediana(w, t, abiertos),
        "estado": stats.status.name,
        "gap_solver": gap,
        "tiempo_s": time.time() - inicio,
    }
