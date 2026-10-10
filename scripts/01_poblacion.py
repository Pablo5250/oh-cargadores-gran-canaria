"""Población por sección censal de Gran Canaria (Censo 2021, INE).

Une dos fuentes del INE:
  1. C2021_Indicadores.csv: una fila por sección censal; la columna t1_1 es la
     población total.
  2. Polígonos de las secciones censales de 2021 (servicio OGC API del INE).

Resultado: data/processed/secciones_gc.gpkg (polígonos con su población) y
data/processed/secciones_gc.csv (una fila por sección con su centroide).
"""

from pathlib import Path

import geopandas as gpd
import pandas as pd
import requests

RAIZ = Path(__file__).resolve().parents[1]
RAW = RAIZ / "data" / "raw"
PROCESSED = RAIZ / "data" / "processed"

URL_CENSO = "https://www.ine.es/censos2021/C2021_Indicadores.csv"
URL_SECCIONES = (
    "https://www.ine.es/geoserver/ogc/features/v1/collections/"
    "WMS_INE_SECCIONES_G01:Secciones_2021/items"
)
# Rectángulo (lon_min, lat_min, lon_max, lat_max) que cubre Gran Canaria
# y ninguna otra isla.
BBOX_GC = "-15.85,27.72,-15.35,28.19"


def descargar(url, destino, **params):
    """Descarga un fichero solo si no lo tenemos ya."""
    if not destino.exists():
        print(f"Descargando {destino.name}...")
        respuesta = requests.get(url, params=params, timeout=300)
        respuesta.raise_for_status()
        destino.write_bytes(respuesta.content)


def leer_censo():
    """Paso 1: tabla de población por sección."""
    fichero = RAW / "C2021_Indicadores.csv"
    descargar(URL_CENSO, fichero)
    censo = pd.read_csv(fichero, dtype=str)  # dtype=str conserva los ceros a la izquierda
    censo["CUSEC"] = censo["cpro"] + censo["cmun"] + censo["dist"] + censo["secc"]
    censo["poblacion"] = censo["t1_1"].astype(int)
    return censo[["CUSEC", "poblacion"]]


def leer_secciones():
    """Paso 2: polígonos de las secciones de Gran Canaria."""
    fichero = RAW / "secciones_2021_gc.geojson"
    if not fichero.exists():
        print("Descargando polígonos de las secciones...")
        features = []
        url, params = URL_SECCIONES, {"f": "json", "limit": 200, "bbox": BBOX_GC}
        # El servicio devuelve los resultados por páginas de 200; seguimos el
        # enlace "next" hasta que no quede ninguna.
        while url:
            pagina = requests.get(url, params=params, timeout=120).json()
            features += pagina["features"]
            url = next((l["href"] for l in pagina["links"] if l["rel"] == "next"), None)
            params = None  # el enlace "next" ya incluye los parámetros
        gpd.GeoDataFrame.from_features(features, crs="EPSG:4326").to_file(fichero)
    secciones = gpd.read_file(fichero)
    # El servicio mezcla polígonos de distrito y de sección. Si no quitamos los
    # distritos, contaríamos a la misma gente dos veces.
    return secciones[(secciones["TIPO"] != "DISTRITO") & (secciones["CPRO"] == "35")]


def main():
    RAW.mkdir(parents=True, exist_ok=True)
    PROCESSED.mkdir(parents=True, exist_ok=True)

    # Paso 3: unir ambas tablas por el código de sección.
    gc = leer_secciones().merge(leer_censo(), on="CUSEC", how="left")
    if gc["poblacion"].isna().any():
        print(f"Aviso: {gc['poblacion'].isna().sum()} secciones sin población")

    # Centroide de cada sección = su "punto de demanda" en el modelo.
    # Se calcula en UTM 28N (coordenadas en metros) para que sea correcto.
    centroides = gc.to_crs("EPSG:32628").centroid.to_crs("EPSG:4326")
    gc["lon"], gc["lat"] = centroides.x, centroides.y

    columnas = ["CUSEC", "CUMUN", "NMUN", "poblacion", "lon", "lat"]
    gc[columnas + ["geometry"]].to_file(PROCESSED / "secciones_gc.gpkg")
    gc[columnas].to_csv(PROCESSED / "secciones_gc.csv", index=False)

    # Comprobaciones: el total debe rondar los 856.000 habitantes de 2021
    # y deben salir los 21 municipios de la isla.
    print(f"Secciones: {len(gc)}")
    print(f"Municipios: {gc['NMUN'].nunique()}")
    print(f"Población total: {int(gc['poblacion'].sum()):,}".replace(",", "."))


if __name__ == "__main__":
    main()
