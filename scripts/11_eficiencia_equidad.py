"""Extensión: eficiencia frente a equidad.

A) Indicadores de eficiencia y equidad de las soluciones óptimas de la p-mediana
   (eficiencia) y de la cobertura máxima (equidad) para p = 10, 20, 30.
B) Frente de Pareto para p = 10 con el método de la ε-restricción: minimizar el
   tiempo medio exigiendo cubrir a <= 10 min al menos un ε de la población,
   para varios ε entre lo que cubre la p-mediana y el máximo posible.

Salida: results/indicadores_equidad.csv, results/frente_pareto_p10.csv,
        figures/frente_pareto_p10.png
Uso:    python scripts/11_eficiencia_equidad.py          (A y B)
        python scripts/11_eficiencia_equidad.py --solo-A
"""

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
from src.exacto import pmediana_exacta  # noqa: E402
from src.modelo import cargar_datos, cobertura, coste_pmediana, tiempo_al_mas_cercano  # noqa: E402

PROCESSED = RAIZ / "data" / "processed"
RESULTS = RAIZ / "results"
FIGURAS = RAIZ / "figures"
UMBRAL_MIN = 10


def percentil_ponderado(valores, pesos, q):
    """Tiempo que no supera el q % de la POBLACIÓN (no de las secciones)."""
    orden = np.argsort(valores)
    acumulado = np.cumsum(pesos[orden]) / pesos.sum()
    return float(valores[orden][np.searchsorted(acumulado, q / 100)])


def indicadores(w, t, abiertos):
    minutos = tiempo_al_mas_cercano(t, abiertos)
    return {
        "tiempo_medio_min": coste_pmediana(w, t, abiertos),
        "cubierto_10min": cobertura(w, t, abiertos, 10),
        "cubierto_15min": cobertura(w, t, abiertos, 15),
        "poblacion_a_mas_de_20min": float(w[minutos > 20].sum() / w.sum()),
        "percentil_95_min": percentil_ponderado(minutos, w, 95),
        "tiempo_maximo_min": float(minutos.max()),
    }


def parte_a(w, t):
    filas = []
    for nombre, fichero in [("p-mediana", "optimo_pmediana.csv"), ("cobertura máxima", "optimo_cobertura.csv")]:
        for _, fila in pd.read_csv(PROCESSED / fichero).iterrows():
            abiertos = [int(j) for j in fila["columnas_abiertas"].split()]
            filas.append({"modelo": nombre, "p": int(fila["p"]), **indicadores(w, t, abiertos)})
    tabla = pd.DataFrame(filas).sort_values(["p", "modelo"])
    tabla.to_csv(RESULTS / "indicadores_equidad.csv", index=False)
    vista = tabla.copy()
    for c in ["cubierto_10min", "cubierto_15min", "poblacion_a_mas_de_20min"]:
        vista[c] = (vista[c] * 100).round(1).astype(str) + " %"
    for c in ["tiempo_medio_min", "percentil_95_min", "tiempo_maximo_min"]:
        vista[c] = vista[c].round(2)
    print(vista.to_string(index=False))


def parte_b(w, t):
    p = 10
    fichero = RESULTS / "frente_pareto_p10.csv"
    hechos = pd.read_csv(fichero) if fichero.exists() else pd.DataFrame(columns=["epsilon"])
    cob_pmediana = cobertura(w, t, [int(j) for j in pd.read_csv(PROCESSED / "optimo_pmediana.csv")
                                    .set_index("p").loc[p, "columnas_abiertas"].split()], UMBRAL_MIN)
    cob_max = pd.read_csv(PROCESSED / "optimo_cobertura.csv").set_index("p").loc[p, "cobertura"]
    # Extremo izquierdo (ε = lo que ya cubre la p-mediana) y 4 puntos hasta el máximo.
    epsilons = np.round(np.linspace(cob_pmediana, cob_max - 1e-6, 5), 6)

    for eps in epsilons:
        if (np.isclose(hechos["epsilon"].astype(float), eps)).any():
            continue  # ya calculado en una ejecución anterior
        print(f"ε = {eps:.2%}: resolviendo...", flush=True)
        r = pmediana_exacta(w, t, p, cobertura_min=eps, umbral_min=UMBRAL_MIN)
        fila = {"epsilon": eps, "estado": r["estado"], "tiempo_s": round(r["tiempo_s"], 1),
                **indicadores(w, t, r["abiertos"]),
                "columnas_abiertas": " ".join(map(str, r["abiertos"]))}
        print(f"  {r['estado']}: tiempo medio {fila['tiempo_medio_min']:.3f} min, "
              f"cubre {fila['cubierto_10min']:.2%}, {r['tiempo_s']:.0f} s", flush=True)
        hechos = pd.concat([hechos, pd.DataFrame([fila])], ignore_index=True)
        hechos.to_csv(fichero, index=False)  # guardar tras cada punto

    hechos = hechos.sort_values("cubierto_10min")
    fig, ax = plt.subplots(figsize=(7, 5))
    ax.plot(hechos["cubierto_10min"] * 100, hechos["tiempo_medio_min"], "o-", color="#264653")
    for _, f in hechos.iterrows():
        ax.annotate(f"{f['tiempo_medio_min']:.2f} min", (f["cubierto_10min"] * 100, f["tiempo_medio_min"]),
                    textcoords="offset points", xytext=(6, -12), fontsize=8)
    ax.set_xlabel(f"Población con cargador a ≤ {UMBRAL_MIN} min (%)  →  más equidad")
    ax.set_ylabel("Tiempo medio por habitante (min)  →  menos eficiencia")
    ax.set_title(f"Frente de Pareto eficiencia-equidad (p = {p}, ε-restricción, óptimos exactos)")
    ax.grid(alpha=0.3)
    fig.savefig(FIGURAS / "frente_pareto_p10.png", dpi=150, bbox_inches="tight")
    print(f"\nGuardado en {fichero} y {FIGURAS / 'frente_pareto_p10.png'}")


def main():
    RESULTS.mkdir(exist_ok=True)
    FIGURAS.mkdir(exist_ok=True)
    w, t, _, _ = cargar_datos()
    print("=== A) Indicadores de las soluciones óptimas ===")
    parte_a(w, t)
    if "--solo-A" not in sys.argv:
        print("\n=== B) Frente de Pareto, p = 10 ===")
        parte_b(w, t)


if __name__ == "__main__":
    main()
