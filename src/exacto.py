"""Soluciones exactas por programación lineal entera (PuLP + HiGHS):
p-mediana (pmediana_exacta) y cobertura máxima (cobertura_exacta).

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

from src.modelo import cobertura, coste_pmediana


def pmediana_exacta(w, t, p, limite_s=900, mostrar=False, cobertura_min=None, umbral_min=10,
                    relajada=False):
    """Devuelve dict(abiertos, coste, estado, gap_solver, tiempo_s, objetivo_solver,
    y_fraccionarias).
    coste = tiempo medio por habitante (min), recalculado con coste_pmediana.

    Si se da cobertura_min (fracción, p. ej. 0.89), se añade la restricción
    "al menos esa fracción de la población con un cargador a <= umbral_min
    minutos" (método de la ε-restricción, para el frente eficiencia-equidad):
        z_i <= sum_{j en N_i} y_j,   sum_i w_i z_i >= cobertura_min * W,   0 <= z_i <= 1

    Con relajada=True, y_j es continua en [0, 1] (relajación lineal): objetivo_solver
    es entonces la cota inferior del óptimo entero, e y_fraccionarias cuenta cuántas
    y_j no salen ni 0 ni 1 (si son 0, la relajación ya da la solución entera).
    """
    n, m = t.shape
    W = w.sum()
    inicio = time.time()

    modelo = pulp.LpProblem("p_mediana", pulp.LpMinimize)
    # En PuLP 4 las variables se crean desde el propio problema.
    if relajada:
        y = modelo.add_variable_matrix("y", range(m), lowBound=0, upBound=1)
    else:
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

    if cobertura_min is not None:
        cubribles = [i for i in range(n) if (t[i] <= umbral_min).any()]
        z = modelo.add_variable_matrix("z", range(len(cubribles)), lowBound=0, upBound=1)
        for k, i in enumerate(cubribles):
            modelo += z[k] <= pulp.lpSum(y[j] for j in np.flatnonzero(t[i] <= umbral_min))
        modelo += pulp.lpSum(w[i] * z[k] for k, i in enumerate(cubribles)) >= cobertura_min * W

    # En PuLP 4, solve() devuelve el estado, el objetivo y la mejor cota inferior.
    stats = modelo.solve(pulp.HiGHS(msg=mostrar, timeLimit=limite_s))

    valores_y = np.array([y[j].value() for j in range(m)])
    abiertos = [j for j in range(m) if valores_y[j] > 0.5]
    gap = None
    if stats.best_bound is not None and stats.objective:
        gap = (stats.objective - stats.best_bound) / abs(stats.objective)
    return {
        "abiertos": abiertos,
        "coste": coste_pmediana(w, t, abiertos),
        "estado": stats.status.name,
        "gap_solver": gap,
        "tiempo_s": time.time() - inicio,
        "objetivo_solver": stats.objective,
        "y_fraccionarias": int(((valores_y > 1e-6) & (valores_y < 1 - 1e-6)).sum()),
    }


def cobertura_exacta(w, t, p, umbral_min=10, limite_s=900, mostrar=False):
    """Cobertura máxima (Church y ReVelle, 1974): abrir p cargadores para
    maximizar la población con un cargador a <= umbral_min minutos.

      max  sum_i w_i z_i
      s.a. z_i <= sum_{j en N_i} y_j   para cada sección i,  N_i = {j : t_ij <= umbral_min}
           sum_j y_j = p
           y_j en {0, 1},  0 <= z_i <= 1

    z_i puede ser continua: al maximizar, vale 1 si la sección tiene algún
    cargador cerca y 0 si no. Las secciones sin ningún candidato a menos del
    umbral no se pueden cubrir y no entran en el modelo.

    Devuelve dict(abiertos, cobertura, coste, estado, gap_solver, tiempo_s):
    cobertura = fracción de la población cubierta; coste = tiempo medio por
    habitante de esa misma solución (para compararla con la p-mediana).
    """
    n, m = t.shape
    inicio = time.time()
    modelo = pulp.LpProblem("cobertura_maxima", pulp.LpMaximize)
    y = modelo.add_variable_matrix("y", range(m), cat="Binary")
    cubribles = [i for i in range(n) if (t[i] <= umbral_min).any()]
    z = modelo.add_variable_matrix("z", range(len(cubribles)), lowBound=0, upBound=1)

    modelo += pulp.lpSum((w[i] / w.sum()) * z[k] for k, i in enumerate(cubribles))
    for k, i in enumerate(cubribles):
        modelo += z[k] <= pulp.lpSum(y[j] for j in np.flatnonzero(t[i] <= umbral_min))
    modelo += pulp.lpSum(y) == p

    stats = modelo.solve(pulp.HiGHS(msg=mostrar, timeLimit=limite_s))
    abiertos = [j for j in range(m) if y[j].value() > 0.5]
    gap = None
    if stats.best_bound is not None and stats.objective:
        gap = (stats.best_bound - stats.objective) / abs(stats.objective)
    return {
        "abiertos": abiertos,
        "cobertura": cobertura(w, t, abiertos, umbral_min),
        "coste": coste_pmediana(w, t, abiertos),
        "estado": stats.status.name,
        "gap_solver": gap,
        "tiempo_s": time.time() - inicio,
    }
