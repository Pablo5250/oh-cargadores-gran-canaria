"""Relajación lineal de la p-mediana (y_j continua en [0, 1]) para p = 10, 20 y 30.

Comprueba con datos propios lo ajustada que es la relajación: si su valor
coincide con el óptimo entero y ninguna y_j sale fraccionaria, el resolutor
no necesita ramificar. Para comparar tiempos en las mismas condiciones, en
cada p se resuelve también el problema entero en la misma ejecución.

Salida: results/relajacion_lineal.csv
"""

import sys
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
from src.exacto import pmediana_exacta  # noqa: E402
from src.modelo import cargar_datos, coste_pmediana  # noqa: E402


def main():
    w, t, _, _ = cargar_datos()
    optimos = pd.read_csv(RAIZ / "data" / "processed" / "optimo_pmediana.csv").set_index("p")
    filas = []
    for p in (10, 20, 30):
        r = pmediana_exacta(w, t, p, relajada=True)
        r_entero = pmediana_exacta(w, t, p)
        entero = coste_pmediana(w, t, [int(j) for j in optimos.loc[p, "columnas_abiertas"].split()])
        hueco = 100 * (entero - r["objetivo_solver"]) / entero
        print(f"p = {p}: relajación {r['objetivo_solver']:.6f} min, óptimo entero {entero:.6f} min, "
              f"diferencia {hueco:.4f} %, y fraccionarias {r['y_fraccionarias']}, relajación {r['tiempo_s']:.0f} s, "
              f"entero {r_entero['tiempo_s']:.0f} s", flush=True)
        filas.append({"p": p, "relajacion_min": r["objetivo_solver"], "optimo_entero_min": entero,
                      "diferencia_pct": hueco, "y_fraccionarias": r["y_fraccionarias"],
                      "estado": r["estado"], "tiempo_relajacion_s": round(r["tiempo_s"], 1),
                      "tiempo_entero_s": round(r_entero["tiempo_s"], 1),
                      "coste_entero_esta_ejecucion": r_entero["coste"]})
    (RAIZ / "results").mkdir(exist_ok=True)
    pd.DataFrame(filas).to_csv(RAIZ / "results" / "relajacion_lineal.csv", index=False)
    print("Guardado en results/relajacion_lineal.csv")


if __name__ == "__main__":
    main()
