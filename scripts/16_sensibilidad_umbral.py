"""Sensibilidad de la cobertura máxima al umbral T (5, 10, 15 y 20 minutos).

Para cada T y p: población cubierta por la cobertura máxima óptima, por la
p-mediana óptima (que no depende de T) y techo con los 294 candidatos abiertos.

Salida: results/sensibilidad_umbral.csv
"""

import sys
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
from src.exacto import cobertura_exacta  # noqa: E402
from src.modelo import cargar_datos, cobertura, tiempo_al_mas_cercano  # noqa: E402

UMBRALES = (5, 10, 15, 20)
VALORES_P = (10, 20, 30)


def main():
    w, t, _, _ = cargar_datos()
    pmediana = pd.read_csv(RAIZ / "data" / "processed" / "optimo_pmediana.csv").set_index("p")
    filas = []
    for T in UMBRALES:
        techo = cobertura(w, t, range(t.shape[1]), T)
        for p in VALORES_P:
            r = cobertura_exacta(w, t, p, T)
            abiertos_pm = [int(j) for j in pmediana.loc[p, "columnas_abiertas"].split()]
            filas.append({
                "umbral_min": T, "p": p, "estado": r["estado"],
                "cobertura_maxima": r["cobertura"], "cobertura_de_la_pmediana": cobertura(w, t, abiertos_pm, T),
                "techo_todos_abiertos": techo, "tiempo_medio_cobertura_min": r["coste"],
                "tiempo_maximo_cobertura_min": float(tiempo_al_mas_cercano(t, r["abiertos"]).max()),
                "tiempo_s": round(r["tiempo_s"], 2),
            })
    tabla = pd.DataFrame(filas)
    (RAIZ / "results").mkdir(exist_ok=True)
    tabla.to_csv(RAIZ / "results" / "sensibilidad_umbral.csv", index=False)
    vista = tabla.copy()
    for c in ["cobertura_maxima", "cobertura_de_la_pmediana", "techo_todos_abiertos"]:
        vista[c] = (vista[c] * 100).round(1)
    print(vista.round(2).to_string(index=False))


if __name__ == "__main__":
    main()
