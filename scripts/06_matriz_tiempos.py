"""Matriz de tiempos en coche: secciones censales (filas) x candidatos (columnas).

Cada celda es el tiempo, en minutos, desde el centroide de una sección hasta un
candidato por la red de carreteras (scripts/05_red_carreteras.py):
  1. Cada punto se engancha a su cruce más cercano del grafo; el tramo hasta
     ese cruce se cuenta a VEL_ACCESO_KMH.
  2. Dijkstra desde cada candidato sobre el grafo invertido: da el tiempo desde
     cualquier cruce HASTA el candidato respetando los sentidos únicos, con
     una ejecución por candidato.

Salida: data/processed/matriz_tiempos.csv y figures/tiempo_candidato_mas_cercano.png
"""

import time
from pathlib import Path

import geopandas as gpd
import matplotlib.pyplot as plt
import networkx as nx
import numpy as np
import osmnx as ox
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
RAW = RAIZ / "data" / "raw"
PROCESSED = RAIZ / "data" / "processed"
FIGURAS = RAIZ / "figures"
VEL_ACCESO_KMH = 30


def enganchar(G, gdf):
    """Cruce más cercano a cada punto y minutos para llegar a él a VEL_ACCESO_KMH."""
    nodos, dist_m = ox.distance.nearest_nodes(G, gdf.geometry.x, gdf.geometry.y, return_dist=True)
    minutos = np.asarray(dist_m) / 1000 / VEL_ACCESO_KMH * 60
    return np.asarray(nodos), minutos, np.asarray(dist_m)


def main():
    G = ox.project_graph(ox.load_graphml(RAW / "red_gc.graphml"), to_crs="EPSG:32628")

    secciones = gpd.read_file(PROCESSED / "secciones_gc.gpkg")
    puntos_sec = gpd.GeoDataFrame(secciones[["CUSEC"]], crs="EPSG:4326",
                                  geometry=gpd.points_from_xy(secciones.lon, secciones.lat)).to_crs("EPSG:32628")
    cand = pd.read_csv(PROCESSED / "candidatos.csv")
    puntos_cand = gpd.GeoDataFrame(cand[["id_candidato"]], crs="EPSG:4326",
                                   geometry=gpd.points_from_xy(cand.lon, cand.lat)).to_crs("EPSG:32628")

    nodo_sec, acc_sec, dist_sec = enganchar(G, puntos_sec)
    nodo_cand, acc_cand, dist_cand = enganchar(G, puntos_cand)
    print(f"Distancia del centroide a la carretera: mediana {np.median(dist_sec):.0f} m, "
          f"máxima {dist_sec.max():.0f} m")
    print(f"Distancia del candidato a la carretera: mediana {np.median(dist_cand):.0f} m, "
          f"máxima {dist_cand.max():.0f} m")

    # Dijkstra desde cada candidato sobre el grafo invertido.
    G_inv = G.reverse(copy=False)
    matriz = np.empty((len(secciones), len(cand)))
    inicio = time.time()
    for j, nodo in enumerate(nodo_cand):
        seg = nx.single_source_dijkstra_path_length(G_inv, nodo, weight="travel_time")
        red_min = np.array([seg[n] for n in nodo_sec]) / 60
        matriz[:, j] = acc_sec + red_min + acc_cand[j]
    print(f"Dijkstra x {len(cand)} candidatos: {time.time() - inicio:.0f} s")

    tabla = pd.DataFrame(matriz.round(2), index=secciones["CUSEC"], columns=cand["id_candidato"])
    tabla.to_csv(PROCESSED / "matriz_tiempos.csv")

    # Comprobaciones de sentido común.
    mas_cercano = matriz.min(axis=1)
    print(f"\nMatriz: {matriz.shape[0]} secciones x {matriz.shape[1]} candidatos")
    print(f"Tiempo máximo entre una sección y un candidato: {matriz.max():.0f} min")
    print(f"Tiempo al candidato más cercano: mediana {np.median(mas_cercano):.1f} min, "
          f"máximo {mas_cercano.max():.1f} min")
    pob = secciones["poblacion"].to_numpy()
    for umbral in (5, 10, 15):
        print(f"  Población con un candidato a <= {umbral} min: {pob[mas_cercano <= umbral].sum() / pob.sum():.1%}")

    secciones["min_cercano"] = mas_cercano
    FIGURAS.mkdir(exist_ok=True)
    fig, ax = plt.subplots(figsize=(9, 9))
    secciones.to_crs("EPSG:32628").plot(column="min_cercano", cmap="magma_r", linewidth=0.1, edgecolor="white",
                                        legend=True, ax=ax,
                                        legend_kwds={"label": "Minutos en coche al candidato más cercano", "shrink": 0.6})
    ax.set_title("Si todos los candidatos tuvieran cargador: tiempo al más cercano")
    ax.set_axis_off()
    fig.savefig(FIGURAS / "tiempo_candidato_mas_cercano.png", dpi=150, bbox_inches="tight")
    print(f"\nGuardado en {FIGURAS / 'tiempo_candidato_mas_cercano.png'}")


if __name__ == "__main__":
    main()
