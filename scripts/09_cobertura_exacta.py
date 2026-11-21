"""Óptimo exacto de la cobertura máxima (umbral de 10 min) para p = 10, 20 y 30,
comparado con la p-mediana en los dos criterios.

Salida: data/processed/optimo_cobertura.csv y figures/cobertura_p10.png
Uso:    python scripts/09_cobertura_exacta.py [p1 p2 ...]
"""

import sys
from pathlib import Path

import geopandas as gpd
import matplotlib.pyplot as plt
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
from src.exacto import cobertura_exacta  # noqa: E402
from src.modelo import cargar_datos, cobertura, tiempo_al_mas_cercano  # noqa: E402

PROCESSED = RAIZ / "data" / "processed"
FIGURAS = RAIZ / "figures"
UMBRAL_MIN = 10
VALORES_P = [int(a) for a in sys.argv[1:]] or [10, 20, 30]


def main():
    w, t, secciones, candidatos = cargar_datos()
    poligonos = gpd.read_file(PROCESSED / "secciones_gc.gpkg").set_index("CUSEC").loc[secciones.index]
    poligonos = poligonos.to_crs("EPSG:32628")
    pmediana = pd.read_csv(PROCESSED / "optimo_pmediana.csv").set_index("p")
    techo = cobertura(w, t, range(t.shape[1]), UMBRAL_MIN)
    print(f"Techo con los 294 candidatos abiertos: {techo:.1%} de la población a <= {UMBRAL_MIN} min\n")

    filas = []
    for p in VALORES_P:
        r = cobertura_exacta(w, t, p, UMBRAL_MIN)
        print(f"p = {p}: {r['estado']}, cubre {r['cobertura']:.2%}, tiempo medio {r['coste']:.3f} min, "
              f"{r['tiempo_s']:.1f} s")
        if p in pmediana.index:
            abiertos_pm = [int(j) for j in pmediana.loc[p, "columnas_abiertas"].split()]
            print(f"        p-mediana óptima: cubre {cobertura(w, t, abiertos_pm, UMBRAL_MIN):.2%}, "
                  f"tiempo medio {pmediana.loc[p, 'coste_min']:.3f} min")
        filas.append({"p": p, "umbral_min": UMBRAL_MIN, "cobertura": round(r["cobertura"], 6),
                      "coste_min": round(r["coste"], 6), "estado": r["estado"],
                      "tiempo_s": round(r["tiempo_s"], 1),
                      "columnas_abiertas": " ".join(map(str, r["abiertos"])),
                      "id_candidatos": " ".join(map(str, candidatos.index[r["abiertos"]]))})

        if p == 10:
            sec = poligonos.copy()
            sec["cubierta"] = tiempo_al_mas_cercano(t, r["abiertos"]) <= UMBRAL_MIN
            elegidos = candidatos.iloc[r["abiertos"]]
            puntos = gpd.GeoDataFrame(elegidos, geometry=gpd.points_from_xy(elegidos.lon, elegidos.lat),
                                      crs="EPSG:4326").to_crs("EPSG:32628")
            fig, ax = plt.subplots(figsize=(9, 9))
            sec[sec["cubierta"]].plot(ax=ax, color="#8ecae6", linewidth=0.1, edgecolor="white")
            sec[~sec["cubierta"]].plot(ax=ax, color="#e5e5e5", linewidth=0.1, edgecolor="white")
            puntos.plot(ax=ax, color="#d62828", markersize=60, marker="*", edgecolor="black", linewidth=0.5)
            ax.set_title(f"Cobertura máxima con p = {p}: {r['cobertura']:.1%} de la población "
                         f"a <= {UMBRAL_MIN} min (azul)")
            ax.set_axis_off()
            FIGURAS.mkdir(exist_ok=True)
            fig.savefig(FIGURAS / "cobertura_p10.png", dpi=150, bbox_inches="tight")

    pd.DataFrame(filas).to_csv(PROCESSED / "optimo_cobertura.csv", index=False)
    print(f"\nGuardado en {PROCESSED / 'optimo_cobertura.csv'}")


if __name__ == "__main__":
    main()
