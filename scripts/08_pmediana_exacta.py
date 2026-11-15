"""Óptimo exacto de la p-mediana para p = 10, 20 y 30.

Es la referencia con la que se calcula el gap de las heurísticas.

Salida: data/processed/optimo_pmediana.csv y figures/pmediana_p10.png
Uso:    python scripts/08_pmediana_exacta.py [p1 p2 ...]
"""

import sys
from pathlib import Path

import geopandas as gpd
import matplotlib.pyplot as plt
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
from src.exacto import pmediana_exacta  # noqa: E402
from src.modelo import cargar_datos, cobertura, tiempo_al_mas_cercano  # noqa: E402

PROCESSED = RAIZ / "data" / "processed"
FIGURAS = RAIZ / "figures"
VALORES_P = [int(a) for a in sys.argv[1:]] or [10, 20, 30]


def dibujar(poligonos, candidatos, t, abiertos, p, coste, fichero):
    sec = poligonos.copy()
    sec["minutos"] = tiempo_al_mas_cercano(t, abiertos)
    elegidos = candidatos.iloc[abiertos]
    puntos = gpd.GeoDataFrame(elegidos, geometry=gpd.points_from_xy(elegidos.lon, elegidos.lat),
                              crs="EPSG:4326").to_crs("EPSG:32628")
    fig, ax = plt.subplots(figsize=(9, 9))
    sec.plot(column="minutos", cmap="magma_r", linewidth=0.1, edgecolor="white", legend=True, ax=ax,
             legend_kwds={"label": "Minutos al cargador asignado", "shrink": 0.6})
    puntos.plot(ax=ax, color="#00b4d8", markersize=60, marker="*", edgecolor="black", linewidth=0.5,
                label=f"Cargador elegido ({p})")
    ax.set_title(f"p-mediana óptima con p = {p}: tiempo medio {coste:.2f} min por habitante")
    ax.legend(loc="lower left")
    ax.set_axis_off()
    fig.savefig(fichero, dpi=150, bbox_inches="tight")


def main():
    w, t, secciones, candidatos = cargar_datos()
    # Polígonos en el mismo orden que las filas de la matriz t.
    poligonos = gpd.read_file(PROCESSED / "secciones_gc.gpkg").set_index("CUSEC").loc[secciones.index]
    poligonos = poligonos.to_crs("EPSG:32628")
    fichero_csv = PROCESSED / "optimo_pmediana.csv"
    previos = pd.read_csv(fichero_csv) if fichero_csv.exists() else pd.DataFrame()

    filas = []
    for p in VALORES_P:
        print(f"p = {p}: resolviendo...", flush=True)
        r = pmediana_exacta(w, t, p)
        ids = candidatos.index[r["abiertos"]].tolist()  # id_candidato reales
        print(f"  estado {r['estado']}, tiempo medio {r['coste']:.4f} min, "
              f"cubierto a 10 min {cobertura(w, t, r['abiertos'], 10):.1%}, "
              f"gap del solver {r['gap_solver']}, {r['tiempo_s']:.0f} s")
        filas.append({"p": p, "coste_min": round(r["coste"], 6), "estado": r["estado"],
                      "gap_solver": r["gap_solver"], "tiempo_s": round(r["tiempo_s"], 1),
                      "columnas_abiertas": " ".join(map(str, r["abiertos"])),
                      "id_candidatos": " ".join(map(str, ids))})
        if p == 10:
            FIGURAS.mkdir(exist_ok=True)
            dibujar(poligonos, candidatos, t, r["abiertos"], p, r["coste"],
                    FIGURAS / "pmediana_p10.png")

    nuevos = pd.DataFrame(filas)
    if not previos.empty:
        nuevos = pd.concat([previos[~previos["p"].isin(nuevos["p"])], nuevos]).sort_values("p")
    nuevos.to_csv(fichero_csv, index=False)
    print(f"\nGuardado en {fichero_csv}")


if __name__ == "__main__":
    main()
