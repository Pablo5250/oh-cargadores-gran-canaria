"""Heurísticas para la p-mediana: voraz y búsqueda local por intercambio (Teitz-Bart).

Todos los métodos del grupo siguen la misma forma, para poder compararlos:

    metodo(w, t, p, rng, max_evals) -> dict(abiertos, coste, evals, historial)

  w          población de cada sección (582,)
  t          minutos de cada sección a cada candidato (582, 294)
  p          número de cargadores a abrir
  rng        np.random.Generator (la semilla se fija fuera)
  max_evals  máximo de llamadas a coste_pmediana (cada llamada = 1 evaluación)

  abiertos   lista de p índices de columna de t
  coste      tiempo medio por habitante de la solución devuelta (min)
  evals      evaluaciones usadas (<= max_evals)
  historial  mejor coste encontrado tras cada evaluación (len == evals)

El coste siempre se calcula con src/modelo.py (no se copia ni se reimplementa),
para que todos los métodos cuenten las evaluaciones igual.
"""

import numpy as np

from src.modelo import coste_pmediana


def voraz(w, t, p, rng, max_evals=20_000):
    """Heurística voraz (greedy) de adición.

    Empieza sin ningún cargador y los abre de uno en uno: en cada paso prueba
    a añadir cada candidato cerrado y abre el que deja el menor coste_pmediana.
    Un paso con k cargadores ya abiertos cuesta (294 - k) evaluaciones; en total
    2.895 para p=10, 5.690 para p=20 y 8.385 para p=30.

    Detalles:
    - rng solo se usa para deshacer empates entre candidatos con el mismo coste
      (y en el caso de presupuesto insuficiente, abajo). En la práctica no hay
      empates, así que el resultado es el mismo con cualquier semilla.
    - historial: las primeras evaluaciones son soluciones incompletas (menos de
      p cargadores). Se guarda igualmente el mínimo acumulado: abrir un cargador
      más nunca empeora el coste, así que la curva baja siempre y acaba en el
      coste de la solución final.
    - Si max_evals no alcanza para completar los p pasos, se dejan de hacer
      pasos voraces, los cargadores que faltan se eligen al azar con rng y se
      gasta 1 evaluación en calcular el coste de esa solución. Para ello, en
      cada paso que no es el último se reserva 1 evaluación.
    """
    n_candidatos = t.shape[1]
    abiertos = []
    evals = 0
    historial = []
    mejor = np.inf       # mejor coste visto hasta ahora (para el historial)
    coste_actual = None  # coste de la solución 'abiertos' actual

    while len(abiertos) < p:
        cerrados = [j for j in range(n_candidatos) if j not in abiertos]

        # ¿Hay presupuesto para este paso completo?
        es_ultimo_paso = len(abiertos) == p - 1
        necesarias = len(cerrados) + (0 if es_ultimo_paso else 1)
        if evals + necesarias > max_evals:
            break

        # Probar a abrir cada candidato cerrado
        costes = np.empty(len(cerrados))
        for k, j in enumerate(cerrados):
            costes[k] = coste_pmediana(w, t, abiertos + [j])
            evals += 1
            mejor = min(mejor, costes[k])
            historial.append(mejor)

        # Abrir el mejor (empates, si los hay, al azar)
        empatados = np.flatnonzero(costes == costes.min())
        k_elegido = rng.choice(empatados)
        abiertos.append(cerrados[k_elegido])
        coste_actual = float(costes[k_elegido])

    # Presupuesto agotado antes de tiempo: completar al azar
    if len(abiertos) < p:
        cerrados = [j for j in range(n_candidatos) if j not in abiertos]
        faltan = p - len(abiertos)
        abiertos += [int(j) for j in rng.choice(cerrados, size=faltan, replace=False)]
        coste_actual = coste_pmediana(w, t, abiertos)
        evals += 1
        mejor = min(mejor, coste_actual)
        historial.append(mejor)

    return dict(abiertos=[int(j) for j in abiertos], coste=coste_actual,
                evals=evals, historial=historial)
