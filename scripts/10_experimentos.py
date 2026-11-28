"""Experimentos: todos los métodos, p = 10, 20, 30, 30 semillas y el mismo presupuesto.

Condiciones (iguales para todos los métodos):
  - max_evals = 20.000 llamadas a coste_pmediana
  - semillas 0..29: cada ejecución recibe np.random.default_rng(semilla)
  - gap respecto al óptimo exacto de Pablo (data/processed/optimo_pmediana.csv),
    recalculado con coste_pmediana a partir de columnas_abiertas, porque coste_min
    está redondeado a 6 decimales (en p=30 hacia arriba)

Guarda:
  results/experimentos.csv  una fila por ejecución: metodo, p, semilla, coste,
                            gap_pct, tiempo_s, evals, optimo_local, abiertos
  results/convergencia.csv  mejor coste cada PASO_CONVERGENCIA evaluaciones; si un
                            método para antes (búsqueda local), se repite su último
                            valor hasta MAX_EVALS (su mejor solución ya no cambia)

Todo es reproducible: con las mismas semillas sale el mismo CSV, salvo tiempo_s.
Cada ejecución se comprueba al momento (coste correcto, nunca por debajo del
óptimo, presupuesto respetado...) y si algo falla el script se para.

Uso: python scripts/10_experimentos.py
"""

import sys
import time
from functools import partial
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
from src.modelo import cargar_datos, coste_pmediana  # noqa: E402
from src.heuristicas import busqueda_aleatoria, voraz, busqueda_local  # noqa: E402
from src.metaheuristicas import recocido_simulado  # noqa: E402

VALORES_P = (10, 20, 30)
SEMILLAS = range(30)
MAX_EVALS = 20_000
PASO_CONVERGENCIA = 100
CARPETA = RAIZ / "results"

# Nombre -> función con la forma común metodo(w, t, p, rng, max_evals)
METODOS = {
    "azar": busqueda_aleatoria,
    "voraz": voraz,
    "BL-azar": busqueda_local,
    "BL-voraz": partial(busqueda_local, inicial="voraz"),
    "RS": recocido_simulado,
    # "AG": algoritmo_genetico,  # cuando el genético de Joel esté en main
}


def optimos_exactos(w, t):
    """Coste óptimo de cada p, recalculado a partir de la solución de Pablo."""
    tabla = pd.read_csv(RAIZ / "data" / "processed" / "optimo_pmediana.csv").set_index("p")
    return {p: coste_pmediana(w, t, [int(j) for j in tabla.loc[p, "columnas_abiertas"].split()])
            for p in VALORES_P}


def comprobar(r, w, t, p, optimo, etiqueta):
    """Para el script si una ejecución no tiene sentido."""
    ab = r["abiertos"]
    assert len(ab) == p and len(set(ab)) == p, f"{etiqueta}: no hay {p} candidatos distintos"
    assert all(0 <= j < t.shape[1] for j in ab), f"{etiqueta}: índice fuera de rango"
    assert abs(r["coste"] - coste_pmediana(w, t, ab)) < 1e-9, f"{etiqueta}: coste mal calculado"
    assert r["coste"] >= optimo - 1e-9, f"{etiqueta}: coste por debajo del óptimo exacto"
    assert 1 <= r["evals"] <= MAX_EVALS, f"{etiqueta}: se pasa del presupuesto"
    h = np.asarray(r["historial"])
    assert len(h) == r["evals"], f"{etiqueta}: historial y evals no coinciden"
    assert np.all(np.diff(h) <= 0), f"{etiqueta}: el historial sube"
    assert abs(h[-1] - r["coste"]) < 1e-9, f"{etiqueta}: el historial no acaba en el coste"


def main():
    w, t, _, _ = cargar_datos()
    optimos = optimos_exactos(w, t)
    puntos = np.arange(PASO_CONVERGENCIA, MAX_EVALS + 1, PASO_CONVERGENCIA)
    filas, convergencia = [], []

    for p in VALORES_P:
        for nombre, metodo in METODOS.items():
            inicio_grupo = time.perf_counter()
            for semilla in SEMILLAS:
                rng = np.random.default_rng(semilla)
                t0 = time.perf_counter()
                r = metodo(w, t, p, rng, max_evals=MAX_EVALS)
                segundos = time.perf_counter() - t0
                comprobar(r, w, t, p, optimos[p], f"{nombre} p={p} semilla={semilla}")

                filas.append(dict(
                    metodo=nombre, p=p, semilla=semilla, coste=r["coste"],
                    gap_pct=100 * (r["coste"] - optimos[p]) / optimos[p],
                    tiempo_s=segundos, evals=r["evals"],
                    optimo_local=r.get("optimo_local"),  # solo la búsqueda local lo da
                    abiertos=" ".join(str(j) for j in sorted(r["abiertos"])),
                ))
                # Mejor coste tras 100, 200, ..., 20.000 evaluaciones
                h = np.asarray(r["historial"])
                valores = h[np.minimum(puntos, len(h)) - 1]
                convergencia += [dict(metodo=nombre, p=p, semilla=semilla, evals=int(k), mejor_coste=v)
                                 for k, v in zip(puntos, valores)]

            gaps = [f["gap_pct"] for f in filas[-len(SEMILLAS):]]
            print(f"p={p:2d} {nombre:9s} gap medio {np.mean(gaps):6.2f} %  "
                  f"({time.perf_counter() - inicio_grupo:5.1f} s)", flush=True)

    CARPETA.mkdir(exist_ok=True)
    df = pd.DataFrame(filas)
    df.to_csv(CARPETA / "experimentos.csv", index=False)
    pd.DataFrame(convergencia).to_csv(CARPETA / "convergencia.csv", index=False)

    # Resumen
    resumen = (df.groupby(["p", "metodo"], sort=False)
                 .agg(gap_medio=("gap_pct", "mean"), gap_mediana=("gap_pct", "median"),
                      gap_min=("gap_pct", "min"), gap_max=("gap_pct", "max"),
                      en_optimo=("gap_pct", lambda g: int((g < 1e-6).sum())),
                      evals_medio=("evals", "mean"), tiempo_medio_s=("tiempo_s", "mean")))
    print("\n" + resumen.round(3).to_string())

    # Comprobación de sentido común: todo método debe mejorar la línea base al azar
    for p in VALORES_P:
        mediana_azar = df[(df.p == p) & (df.metodo == "azar")].coste.median()
        peores = df[(df.p == p) & (df.metodo != "azar") & (df.coste >= mediana_azar)]
        if len(peores):
            print(f"AVISO p={p}: {len(peores)} ejecuciones no mejoran la mediana del azar")
    print(f"\nGuardado en {CARPETA / 'experimentos.csv'} y {CARPETA / 'convergencia.csv'}")


if __name__ == "__main__":
    main()
