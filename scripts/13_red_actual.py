"""Comparación con la red de cargadores actual.

¿Cómo de buena es la red de 48 cargadores que existe hoy (OpenStreetMap, S4)
frente a 48 cargadores bien colocados en nuestros candidatos?
  - Red actual: tiempos de cada sección a los 48 cargadores reales por la red
    de carreteras (misma lógica que la matriz de la S7).
  - Red optimizada: p = 48 con la búsqueda local desde voraz de Adrián (la que
    llegó al óptimo en los experimentos), 30 semillas; si existe el óptimo
    exacto para p = 48 en data/processed/optimo_pmediana.csv, se compara.
  - Además: ¿con cuántos cargadores bien colocados se iguala el tiempo medio
    de la red actual?

Aviso: OSM no tiene cargadores en San Bartolomé de Tirajana ni en Ingenio, así
que la red real es algo mejor de lo que sale aquí.

Salida: results/comparacion_red_actual.csv, figures/red_actual_vs_optimizada.png
"""

import sys
from pathlib import Path

import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
import osmnx as ox
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
from src.heuristicas import busqueda_local  # noqa: E402
from src.modelo import cargar_datos, coste_pmediana, indicadores, indicadores_desde_minutos, tiempo_al_mas_cercano  # noqa: E402
from src.red import matriz_tiempos  # noqa: E402

PROCESSED = RAIZ / "data" / "processed"
RESULTS = RAIZ / "results"
FIGURAS = RAIZ / "figures"
SEMILLAS = range(30)


def main():
    w, t, secciones, candidatos = cargar_datos()
    poligonos = gpd.read_file(PROCESSED / "secciones_gc.gpkg").set_index("CUSEC").loc[secciones.index]
    poligonos = poligonos.to_crs("EPSG:32628")

    # 1. Red actual: minutos de cada sección a su cargador real más cercano
    reales = pd.read_csv(PROCESSED / "cargadores_osm.csv")
    p = len(reales)
    G = ox.project_graph(ox.load_graphml(RAIZ / "data" / "raw" / "red_gc.graphml"), to_crs="EPSG:32628")
    origen = gpd.GeoDataFrame(geometry=gpd.points_from_xy(secciones.lon, secciones.lat), crs="EPSG:4326").to_crs(G.graph["crs"])
    destino = gpd.GeoDataFrame(geometry=gpd.points_from_xy(reales.lon, reales.lat), crs="EPSG:4326").to_crs(G.graph["crs"])
    min_actual = matriz_tiempos(G, origen, destino).min(axis=1)
    filas = [{"red": f"actual (OSM, {p} cargadores)", **indicadores_desde_minutos(w, min_actual)}]

    # 2. Red optimizada con p = 48 (búsqueda local desde voraz, 30 semillas)
    resultados = [busqueda_local(w, t, p, np.random.default_rng(s), inicial="voraz") for s in SEMILLAS]
    mejor = min(resultados, key=lambda r: r["coste"])
    costes = np.array([r["coste"] for r in resultados])
    print(f"Búsqueda local p={p}: mejor {costes.min():.4f}, media {costes.mean():.4f}, peor {costes.max():.4f} min")
    filas.append({"red": f"optimizada ({p}, búsqueda local)", **indicadores(w, t, mejor["abiertos"])})

    # Cifras complementarias que se guardan en results/red_actual_resumen.csv
    resumen = {"p": p, "bl_coste_mejor": costes.min(), "bl_coste_medio": costes.mean(),
               "bl_coste_peor": costes.max(), "semillas": len(costes)}

    optimos = pd.read_csv(PROCESSED / "optimo_pmediana.csv").set_index("p")
    if p in optimos.index:
        abiertos_opt = [int(j) for j in optimos.loc[p, "columnas_abiertas"].split()]
        filas.append({"red": f"óptima exacta ({p})", **indicadores(w, t, abiertos_opt)})
        gap = (costes - coste_pmediana(w, t, abiertos_opt)) / coste_pmediana(w, t, abiertos_opt) * 100
        print(f"Gap de la búsqueda local frente al óptimo exacto: medio {gap.mean():.3f} %, peor {gap.max():.3f} %")
        resumen.update(optimo_exacto=coste_pmediana(w, t, abiertos_opt), bl_gap_medio_pct=gap.mean(),
                       bl_gap_peor_pct=gap.max())

    tabla = pd.DataFrame(filas)
    RESULTS.mkdir(exist_ok=True)
    tabla.to_csv(RESULTS / "comparacion_red_actual.csv", index=False)
    vista = tabla.copy()
    for c in ["cubierto_10min", "cubierto_15min", "poblacion_a_mas_de_20min"]:
        vista[c] = (vista[c] * 100).round(1).astype(str) + " %"
    print("\n" + vista.round(2).to_string(index=False))

    # 3. ¿Con cuántos cargadores bien colocados se iguala la red actual?
    # Es una cota heurística: con k cargadores colocados por la búsqueda local
    # (no por el óptimo exacto) ya basta; no demuestra que menos no basten.
    objetivo = filas[0]["tiempo_medio_min"]
    previo = None
    for k in range(5, p + 1):
        r = busqueda_local(w, t, k, np.random.default_rng(0), inicial="voraz")
        if r["coste"] <= objetivo:
            print(f"\nCon {k} cargadores bien colocados ({r['coste']:.2f} min) ya se iguala el tiempo "
                  f"medio de la red actual de {p} ({objetivo:.2f} min); con {k - 1}, {previo:.3f} min.")
            resumen.update(red_actual_tiempo_medio=objetivo, k_suficiente=k, k_coste=r["coste"],
                           k_menos_uno_coste=previo)
            break
        previo = r["coste"]
    pd.DataFrame([resumen]).to_csv(RESULTS / "red_actual_resumen.csv", index=False)

    # 4. Mapa: red actual frente a red optimizada (misma escala de color)
    sec = poligonos.copy()
    sec["actual"] = min_actual
    sec["optimizada"] = tiempo_al_mas_cercano(t, mejor["abiertos"])
    vmax = float(np.percentile(np.r_[sec["actual"], sec["optimizada"]], 99))
    elegidos = candidatos.iloc[mejor["abiertos"]]
    puntos = {
        "actual": destino,
        "optimizada": gpd.GeoDataFrame(geometry=gpd.points_from_xy(elegidos.lon, elegidos.lat), crs="EPSG:4326").to_crs("EPSG:32628"),
    }
    fig, ejes = plt.subplots(1, 2, figsize=(15, 7.5))
    for ax, col, titulo in [(ejes[0], "actual", f"Red actual ({p} cargadores en OSM)"),
                            (ejes[1], "optimizada", f"Los mismos {p}, bien colocados")]:
        sec.plot(column=col, cmap="magma_r", vmin=0, vmax=vmax, linewidth=0.1, edgecolor="white", ax=ax)
        puntos[col].plot(ax=ax, color="#00b4d8", markersize=18, edgecolor="black", linewidth=0.3)
        media = float(w @ sec[col].to_numpy() / w.sum())
        ax.set_title(f"{titulo}\ntiempo medio {media:.2f} min por habitante")
        ax.set_axis_off()
    barra = fig.colorbar(plt.cm.ScalarMappable(cmap="magma_r", norm=plt.Normalize(0, vmax)), ax=ejes, shrink=0.6)
    barra.set_label("Minutos al cargador más cercano")
    fig.savefig(FIGURAS / "red_actual_vs_optimizada.png", dpi=150, bbox_inches="tight")
    print(f"\nGuardado en {RESULTS / 'comparacion_red_actual.csv'} y {FIGURAS / 'red_actual_vs_optimizada.png'}")


if __name__ == "__main__":
    main()
