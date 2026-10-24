"""Red de carreteras de Gran Canaria para coche (OpenStreetMap, con OSMnx).

Cada arista del grafo es un tramo de vía entre dos cruces y lleva su longitud
(m), su velocidad (km/h) y su tiempo de viaje (s). Si OSM no da la velocidad
máxima de un tramo, OSMnx usa la media de los tramos del mismo tipo de vía.

Salida: data/raw/red_gc.graphml (se regenera con este script; es grande y no
se sube a GitHub) y figures/red_carreteras.png
"""

from pathlib import Path

import geopandas as gpd
import matplotlib.pyplot as plt
import osmnx as ox

RAIZ = Path(__file__).resolve().parents[1]
RAW = RAIZ / "data" / "raw"
PROCESSED = RAIZ / "data" / "processed"
FIGURAS = RAIZ / "figures"

ox.settings.use_cache = True
ox.settings.cache_folder = str(RAW / "osmnx_cache")
ox.settings.requests_timeout = 300
ox.settings.http_user_agent = "oh-cargadores-gran-canaria/1.0 (proyecto universitario ULPGC)"


def main():
    # Contorno de la isla = unión de todas las secciones censales. Se amplía
    # 200 m para no perder las carreteras que van pegadas a la costa.
    secciones = gpd.read_file(PROCESSED / "secciones_gc.gpkg").to_crs("EPSG:32628")
    isla = gpd.GeoSeries([secciones.union_all().buffer(200)], crs="EPSG:32628").to_crs("EPSG:4326")[0]

    fichero = RAW / "red_gc.graphml"
    if fichero.exists():
        G = ox.load_graphml(fichero)
    else:
        print("Descargando la red de carreteras (puede tardar unos minutos)...")
        G = ox.graph_from_polygon(isla, network_type="drive")
        # Solo la parte fuertemente conexa: desde cualquier cruce se puede ir
        # a cualquier otro y volver, respetando los sentidos únicos.
        G = ox.truncate.largest_component(G, strongly=True)
        G = ox.add_edge_speeds(G)        # km/h; imputa las que falten
        G = ox.add_edge_travel_times(G)  # segundos
        ox.save_graphml(G, fichero)

    aristas = ox.graph_to_gdfs(G, nodes=False)
    con_velocidad = aristas["maxspeed"].notna().mean() if "maxspeed" in aristas else 0
    print(f"Cruces (nodos): {G.number_of_nodes():,}".replace(",", "."))
    print(f"Tramos (aristas): {G.number_of_edges():,}".replace(",", "."))
    print(f"Kilómetros de vía: {aristas['length'].sum() / 1000:,.0f}".replace(",", "."))
    print(f"Tramos con velocidad máxima en OSM: {con_velocidad:.0%} (el resto, imputada)")
    print("\nVelocidad media por tipo de vía (km/h):")
    tipo = aristas["highway"].astype(str)
    principales = tipo.value_counts().head(8).index
    print(aristas[tipo.isin(principales)].groupby(tipo)["speed_kph"].mean().round(0).to_string())

    FIGURAS.mkdir(exist_ok=True)
    fig, ax = plt.subplots(figsize=(9, 9))
    aristas.to_crs("EPSG:32628").plot(ax=ax, column="speed_kph", cmap="plasma", linewidth=0.3,
                                      legend=True, legend_kwds={"label": "Velocidad (km/h)", "shrink": 0.6})
    ax.set_title(f"Red de carreteras de Gran Canaria (OpenStreetMap): "
                 f"{aristas['length'].sum() / 1000:,.0f} km".replace(",", "."))
    ax.set_axis_off()
    fig.savefig(FIGURAS / "red_carreteras.png", dpi=150, bbox_inches="tight")
    print(f"\nGuardado en {FIGURAS / 'red_carreteras.png'}")


if __name__ == "__main__":
    main()
