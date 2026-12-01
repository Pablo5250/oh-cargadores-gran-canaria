"""Tiempos en coche por la red de carreteras (la misma lógica que scripts/06_matriz_tiempos.py)."""

import networkx as nx
import numpy as np
import osmnx as ox

VEL_ACCESO_KMH = 30


def enganchar(G, puntos):
    """Cruce más cercano a cada punto (GeoDataFrame en el CRS del grafo) y
    minutos para llegar a él a VEL_ACCESO_KMH."""
    nodos, dist_m = ox.distance.nearest_nodes(G, puntos.geometry.x, puntos.geometry.y, return_dist=True)
    return np.asarray(nodos), np.asarray(dist_m) / 1000 / VEL_ACCESO_KMH * 60


def matriz_tiempos(G, origenes, destinos):
    """Minutos desde cada origen hasta cada destino (filas x columnas).
    Dijkstra desde cada destino sobre el grafo invertido (sentidos únicos)."""
    nodo_o, acc_o = enganchar(G, origenes)
    nodo_d, acc_d = enganchar(G, destinos)
    G_inv = G.reverse(copy=False)
    matriz = np.empty((len(origenes), len(destinos)))
    for j, nodo in enumerate(nodo_d):
        seg = nx.single_source_dijkstra_path_length(G_inv, nodo, weight="travel_time")
        matriz[:, j] = acc_o + np.array([seg[n] for n in nodo_o]) / 60 + acc_d[j]
    return matriz
