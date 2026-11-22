"""Metaheurísticas para la p-mediana: recocido simulado (y, más adelante, algoritmo genético).

Misma forma común que src/heuristicas.py:

    metodo(w, t, p, rng, max_evals) -> dict(abiertos, coste, evals, historial)

El coste siempre se calcula con src/modelo.coste_pmediana (1 llamada = 1 evaluación)
y toda la aleatoriedad sale de rng, para que los experimentos sean reproducibles.
"""

import math

import numpy as np

from src.modelo import coste_pmediana

# Parámetros del recocido (justificación en el docstring de recocido_simulado)
PROB_ACEPTACION_INICIAL = 0.8
PROB_ACEPTACION_FINAL = 0.001
MUESTRAS_CALIBRACION = 100


def _vecino_intercambio(abiertos, n_candidatos, rng):
    """Cierra un abierto y abre un cerrado, ambos al azar: sigue habiendo p distintos."""
    cerrados = np.setdiff1d(np.arange(n_candidatos), abiertos)
    vecino = abiertos.copy()
    vecino[rng.integers(len(abiertos))] = cerrados[rng.integers(len(cerrados))]
    return vecino


def recocido_simulado(w, t, p, rng, max_evals=20_000):
    """Recocido simulado (Kirkpatrick et al., 1983) para la p-mediana.

    - Solución: array de p candidatos abiertos. Inicial: p al azar.
    - Vecino: intercambio (cerrar un abierto y abrir un cerrado), así siempre hay p.
    - Aceptación (Metropolis): si Δ = coste(vecino) - coste(actual) <= 0 se acepta;
      si no, se acepta con probabilidad exp(-Δ/T).
    - Enfriamiento geométrico: T <- α·T tras cada evaluación.

    Parámetros, calibrados con los propios datos en vez de fijados a mano:
    - Se evalúan hasta MUESTRAS_CALIBRACION vecinos de la solución inicial y se toma
      la media Δ̄ de los empeoramientos (Δ > 0).
    - T0 = -Δ̄ / ln(0,8): al principio se acepta ~80 % de los empeoramientos típicos.
    - Tf = -Δmin / ln(0,001), con Δmin el menor empeoramiento observado: al final ni
      los empeoramientos más pequeños se aceptan (búsqueda local pura). Calibrar Tf
      con la media Δ̄ no sirve: la inflan unos pocos intercambios muy malos y al final
      un empeoramiento pequeño se seguía aceptando ~47 % de las veces (gap medio
      4-6 % frente a <1 % con Δmin, 5 semillas, p = 10/20/30).
    - α = (Tf/T0)^(1/n), con n = evaluaciones restantes: el enfriamiento ocupa
      exactamente el presupuesto, sea cual sea max_evals.

    Las evaluaciones de calibración cuentan para max_evals y entran en el historial.
    Como se aceptan empeoramientos, se guarda aparte la mejor solución vista y se
    devuelve esa.
    """
    n_candidatos = t.shape[1]
    evals = 0
    historial = []

    def evaluar(solucion):
        nonlocal evals, mejor, coste_mejor
        c = coste_pmediana(w, t, solucion)
        evals += 1
        if c < coste_mejor:
            mejor, coste_mejor = solucion.copy(), c
        historial.append(coste_mejor)
        return c

    mejor, coste_mejor = None, math.inf
    actual = rng.choice(n_candidatos, size=p, replace=False)
    coste_actual = evaluar(actual)

    # Calibración: ~10 % del presupuesto como mucho, y nunca más de 100 evaluaciones
    n_calibracion = min(MUESTRAS_CALIBRACION, (max_evals - 1) // 10)
    empeoramientos = []
    for _ in range(n_calibracion):
        delta = evaluar(_vecino_intercambio(actual, n_candidatos, rng)) - coste_actual
        if delta > 0:
            empeoramientos.append(delta)
    delta_medio = np.mean(empeoramientos) if empeoramientos else 1e-3
    delta_minimo = np.min(empeoramientos) if empeoramientos else 1e-3

    temperatura = -delta_medio / math.log(PROB_ACEPTACION_INICIAL)
    t_final = -delta_minimo / math.log(PROB_ACEPTACION_FINAL)
    restantes = max_evals - evals
    alfa = (t_final / temperatura) ** (1 / restantes) if restantes > 0 else 1.0

    while evals < max_evals:
        vecino = _vecino_intercambio(actual, n_candidatos, rng)
        coste_vecino = evaluar(vecino)
        delta = coste_vecino - coste_actual
        if delta <= 0 or rng.random() < math.exp(-delta / temperatura):
            actual, coste_actual = vecino, coste_vecino
        temperatura *= alfa

    return dict(abiertos=[int(j) for j in mejor], coste=coste_mejor,
                evals=evals, historial=historial)
