"""Heurísticas para la p-mediana: búsqueda aleatoria (línea base), voraz y
búsqueda local por intercambio (Teitz-Bart).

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


def busqueda_aleatoria(w, t, p, rng, max_evals=20_000):
    """Línea base: genera max_evals soluciones al azar y devuelve la mejor.

    Es la misma idea que scripts/07_soluciones_aleatorias.py, pero con la forma
    común y gastando el mismo presupuesto que los demás métodos, para poder
    compararla con ellos en igualdad de condiciones.
    """
    n_candidatos = t.shape[1]
    mejor, coste_mejor = None, np.inf
    historial = []
    for _ in range(max_evals):
        solucion = rng.choice(n_candidatos, size=p, replace=False)
        c = coste_pmediana(w, t, solucion)
        if c < coste_mejor:
            mejor, coste_mejor = solucion, c
        historial.append(coste_mejor)
    return dict(abiertos=[int(j) for j in mejor], coste=float(coste_mejor),
                evals=max_evals, historial=historial)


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


# Una mejora debe bajar el coste al menos esto. Sin tolerancia, dos soluciones
# con el mismo coste podrían diferir en ~1e-16 por redondeo y la búsqueda
# podría ir y volver entre ellas sin fin.
TOLERANCIA = 1e-12


def busqueda_local(w, t, p, rng, max_evals=20_000, inicial=None):
    """Búsqueda local por intercambio de Teitz y Bart (1968), con primera mejora.

    Vecindad: todas las soluciones que se obtienen cerrando un cargador abierto
    i y abriendo uno cerrado j (p * (294 - p) vecinos).

    Esquema (el original de Teitz-Bart):
        repetir vueltas:
            para cada candidato cerrado j, en orden aleatorio (rng):
                probar a cambiar j por cada uno de los p abiertos (p evaluaciones)
                si el mejor de esos p cambios baja el coste, aplicarlo
        hasta una vuelta completa sin ninguna mejora (óptimo local)
        o hasta que no quede presupuesto para probar otro j.

    Primera mejora frente a mejor mejora: aquí se acepta el cambio en cuanto un
    candidato j mejora (sin mirar el resto de la vecindad). La mejor mejora
    gastaría p * (294 - p) evaluaciones en CADA movimiento (2.840 con p=10,
    7.920 con p=30): con max_evals = 20.000, y tras gastar parte en la voraz,
    apenas podría hacer 1-6 movimientos. La primera mejora hace muchos
    movimientos con el mismo presupuesto. Al recorrer los j en orden aleatorio,
    cada semilla puede llegar a un óptimo local distinto.

    inicial (solución de partida):
        None      p candidatos al azar con rng (1 evaluación)
        "voraz"   ejecuta voraz(); sus evaluaciones cuentan en max_evals y su
                  historial va al principio del historial devuelto
        lista     esos p índices de columna (1 evaluación)

    Al llegar a un óptimo local la función termina, aunque sobre presupuesto.
    Además de las claves comunes, devuelve optimo_local (bool): True si se
    comprobó que ningún intercambio mejora la solución final.
    """
    n_candidatos = t.shape[1]

    # 1. Solución de partida
    if isinstance(inicial, str) and inicial == "voraz":
        r = voraz(w, t, p, rng, max_evals)
        abiertos, coste = list(r["abiertos"]), r["coste"]
        evals, historial = r["evals"], list(r["historial"])
    else:
        if inicial is None:
            abiertos = [int(j) for j in rng.choice(n_candidatos, size=p, replace=False)]
        else:
            abiertos = [int(j) for j in inicial]
            if len(abiertos) != p or len(set(abiertos)) != p:
                raise ValueError(f"inicial debe tener {p} candidatos distintos")
        coste = coste_pmediana(w, t, abiertos)
        evals, historial = 1, [coste]
    mejor = historial[-1]  # mejor coste visto (solo se aceptan mejoras: == coste)

    # 2. Vueltas de Teitz-Bart
    optimo_local = False
    sin_presupuesto = False
    while not sin_presupuesto:
        hubo_mejora = False
        cerrados = [j for j in range(n_candidatos) if j not in abiertos]
        for j in rng.permutation(cerrados):
            if evals + p > max_evals:
                sin_presupuesto = True
                break

            # Probar a abrir j cerrando cada uno de los p abiertos
            costes = np.empty(p)
            for k in range(p):
                vecino = abiertos.copy()
                vecino[k] = int(j)
                costes[k] = coste_pmediana(w, t, vecino)
                evals += 1
                mejor = min(mejor, costes[k])
                historial.append(mejor)

            # Aplicar el mejor de esos p cambios si mejora (primera mejora en j)
            k_mejor = int(np.argmin(costes))
            if costes[k_mejor] < coste - TOLERANCIA:
                abiertos[k_mejor] = int(j)
                coste = float(costes[k_mejor])
                hubo_mejora = True

        # Una vuelta completa sin cambios = se probaron todos los vecinos
        if not sin_presupuesto and not hubo_mejora:
            optimo_local = True
            break

    return dict(abiertos=[int(j) for j in abiertos], coste=float(coste),
                evals=evals, historial=historial, optimo_local=optimo_local)
