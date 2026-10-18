"""Puntos de recarga de vehículos eléctricos que ya existen en Gran Canaria.

Fuente: OpenStreetMap (etiqueta amenity=charging_station), consultado con la
Overpass API. Licencia de los datos: ODbL (© colaboradores de OpenStreetMap).

Salida: data/processed/cargadores_osm.csv y figures/cargadores_existentes.png
"""

import json
from pathlib import Path

import geopandas as gpd
import matplotlib.pyplot as plt
import pandas as pd
import requests
from matplotlib.colors import LogNorm

RAIZ = Path(__file__).resolve().parents[1]
RAW = RAIZ / "data" / "raw"
PROCESSED = RAIZ / "data" / "processed"
FIGURAS = RAIZ / "figures"

URL_OVERPASS = "https://overpass-api.de/api/interpreter"
# Mismo rectángulo que para las secciones, en el orden que pide Overpass:
# (lat_min, lon_min, lat_max, lon_max).
CONSULTA = """
[out:json][timeout:90];
nwr["amenity"="charging_station"](27.72,-15.85,28.19,-15.35);
out center tags;
"""


def descargar_cargadores():
    fichero = RAW / "cargadores_osm.json"
    if not fichero.exists():
        print("Consultando OpenStreetMap...")
        # Overpass rechaza (error 406) las peticiones sin un User-Agent propio.
        cabeceras = {"User-Agent": "oh-cargadores-gran-canaria/1.0 (proyecto universitario ULPGC)"}
        r = requests.post(URL_OVERPASS, data={"data": CONSULTA}, headers=cabeceras, timeout=120)
        r.raise_for_status()
        fichero.write_text(r.text, encoding="utf-8")
    elementos = json.loads(fichero.read_text(encoding="utf-8"))["elements"]

    filas = []
    for e in elementos:
        # Un cargador puede estar dibujado como punto (node) o como área (way);
        # para las áreas, Overpass nos da su centro.
        punto = e if e["type"] == "node" else e["center"]
        tags = e.get("tags", {})
        filas.append({
            "osm_id": f"{e['type']}/{e['id']}",
            "nombre": tags.get("name", ""),
            "operador": tags.get("operator", ""),
            "puntos_de_carga": tags.get("capacity", ""),
            "acceso": tags.get("access", ""),
            "lon": punto["lon"],
            "lat": punto["lat"],
        })
    return pd.DataFrame(filas)


def main():
    PROCESSED.mkdir(parents=True, exist_ok=True)
    FIGURAS.mkdir(exist_ok=True)

    secciones = gpd.read_file(PROCESSED / "secciones_gc.gpkg")
    df = descargar_cargadores()
    cargadores = gpd.GeoDataFrame(df, geometry=gpd.points_from_xy(df.lon, df.lat), crs="EPSG:4326")

    # Asignar a cada cargador su municipio (unión espacial con las secciones).
    # Los que caen fuera de todas las secciones (por ejemplo, en un muelle) se quedan sin municipio.
    cargadores = gpd.sjoin(cargadores, secciones[["NMUN", "geometry"]], how="left", predicate="within")
    cargadores = cargadores.drop(columns="index_right")
    cargadores.drop(columns="geometry").to_csv(PROCESSED / "cargadores_osm.csv", index=False)

    print(f"Cargadores en OpenStreetMap: {len(cargadores)}")
    print(f"Fuera de las secciones censales: {cargadores['NMUN'].isna().sum()}")
    print(f"Sin acceso público declarado (private/customers): "
          f"{cargadores['acceso'].isin(['private', 'customers']).sum()}")
    print("\nCargadores por municipio:")
    por_municipio = cargadores["NMUN"].value_counts()
    poblacion = secciones.groupby("NMUN")["poblacion"].sum()
    tabla = pd.DataFrame({"cargadores": por_municipio, "poblacion": poblacion}).fillna(0).astype(int)
    # Municipios sin cargadores: el cociente queda vacío (NaN) en vez de infinito.
    tabla["hab_por_cargador"] = (tabla["poblacion"] / tabla["cargadores"].where(tabla["cargadores"] > 0)).round(0)
    print(tabla.sort_values("cargadores", ascending=False).to_string())

    # Mapa: densidad de población de fondo y los cargadores encima.
    sec = secciones.to_crs("EPSG:32628")
    sec["densidad"] = sec["poblacion"] / (sec.area / 1e6)
    fig, ax = plt.subplots(figsize=(9, 9))
    sec.plot(column="densidad", cmap="Greys", norm=LogNorm(vmin=1, vmax=sec["densidad"].max()),
             linewidth=0, ax=ax, legend=True,
             legend_kwds={"label": "Habitantes por km² (escala logarítmica)", "shrink": 0.6})
    cargadores.to_crs("EPSG:32628").plot(ax=ax, color="#d62728", markersize=12,
                                         edgecolor="white", linewidth=0.4,
                                         label=f"Punto de recarga ({len(cargadores)})")
    ax.set_title("Puntos de recarga existentes en Gran Canaria (OpenStreetMap)")
    ax.legend(loc="lower left")
    ax.set_axis_off()
    fig.savefig(FIGURAS / "cargadores_existentes.png", dpi=150, bbox_inches="tight")
    print(f"\nGuardado en {FIGURAS / 'cargadores_existentes.png'}")


if __name__ == "__main__":
    main()
