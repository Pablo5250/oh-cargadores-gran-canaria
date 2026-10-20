"""Ubicaciones candidatas para nuevos puntos de recarga.

Un candidato es un sitio donde la gente ya aparca un rato y hay conexión
eléctrica fácil: gasolineras, supermercados y centros comerciales
(OpenStreetMap, vía Overpass API). Los aparcamientos se descartan: son
demasiados (unos 1.500), muy heterogéneos y casi siempre están junto a
alguno de los anteriores.

Los candidatos a menos de DISTANCIA_MIN_M entre sí se fusionan en uno, porque
para el modelo son el mismo sitio y así el problema es más pequeño.

Salida: data/processed/candidatos.csv y figures/candidatos.png
"""

import json
import time
from pathlib import Path

import geopandas as gpd
import matplotlib.pyplot as plt
import pandas as pd
import requests

RAIZ = Path(__file__).resolve().parents[1]
RAW = RAIZ / "data" / "raw"
PROCESSED = RAIZ / "data" / "processed"
FIGURAS = RAIZ / "figures"

URL_OVERPASS = "https://overpass-api.de/api/interpreter"
CABECERAS = {"User-Agent": "oh-cargadores-gran-canaria/1.0 (proyecto universitario ULPGC)"}
BBOX = "(27.72,-15.85,28.19,-15.35)"  # Gran Canaria (lat_min, lon_min, lat_max, lon_max)
DISTANCIA_MIN_M = 300

# Orden = prioridad al fusionar candidatos cercanos.
TIPOS = {
    "centro_comercial": 'nwr["shop"="mall"]',
    "gasolinera": 'nwr["amenity"="fuel"]',
    "supermercado": 'nwr["shop"="supermarket"]',
}
COLORES = {"centro_comercial": "#9467bd", "gasolinera": "#d62728", "supermercado": "#1f77b4"}


def consultar_overpass(filtro, reintentos=4, espera_s=20):
    """Overpass se satura a menudo (errores 429/502/504): reintentamos con pausas."""
    consulta = f"[out:json][timeout:90];{filtro}{BBOX};out center tags;"
    for intento in range(1, reintentos + 1):
        try:
            r = requests.post(URL_OVERPASS, data={"data": consulta}, headers=CABECERAS, timeout=120)
            if r.status_code == 200:
                return r.json()["elements"]
            print(f"  Overpass respondió {r.status_code} (intento {intento}/{reintentos})")
        except requests.RequestException as e:
            print(f"  Error de conexión: {e} (intento {intento}/{reintentos})")
        time.sleep(espera_s)
    raise RuntimeError("Overpass no responde; vuelve a intentarlo más tarde.")


def descargar(tipo, filtro):
    fichero = RAW / f"candidatos_{tipo}.json"
    if not fichero.exists():
        print(f"Descargando {tipo}...")
        fichero.write_text(json.dumps(consultar_overpass(filtro)), encoding="utf-8")
        time.sleep(5)  # no saturar el servidor
    filas = []
    for e in json.loads(fichero.read_text(encoding="utf-8")):
        punto = e if e["type"] == "node" else e.get("center")
        if punto:
            filas.append({"osm_id": f"{e['type']}/{e['id']}", "tipo": tipo,
                          "nombre": e.get("tags", {}).get("name", ""),
                          "lon": punto["lon"], "lat": punto["lat"]})
    return filas


def fusionar_cercanos(gdf, distancia_m):
    """Recorre los candidatos por orden de prioridad y se queda con uno solo si
    no hay otro ya elegido a menos de distancia_m."""
    elegidos = []
    for i, punto in zip(gdf.index, gdf.geometry):
        if all(punto.distance(gdf.geometry[j]) >= distancia_m for j in elegidos):
            elegidos.append(i)
    return gdf.loc[elegidos]


def main():
    RAW.mkdir(parents=True, exist_ok=True)
    FIGURAS.mkdir(exist_ok=True)

    df = pd.DataFrame([f for tipo, filtro in TIPOS.items() for f in descargar(tipo, filtro)])
    cand = gpd.GeoDataFrame(df, geometry=gpd.points_from_xy(df.lon, df.lat), crs="EPSG:4326")

    # Solo los que caen dentro de la isla, con su municipio.
    secciones = gpd.read_file(PROCESSED / "secciones_gc.gpkg")
    cand = gpd.sjoin(cand, secciones[["NMUN", "geometry"]], how="inner", predicate="within")
    cand = cand.drop(columns="index_right").to_crs("EPSG:32628")  # metros, para medir distancias
    print(f"Candidatos en bruto: {len(cand)}")
    print(cand["tipo"].value_counts().to_string())

    cand = fusionar_cercanos(cand.reset_index(drop=True), DISTANCIA_MIN_M)
    cand.insert(0, "id_candidato", range(len(cand)))
    print(f"\nTras fusionar los que están a menos de {DISTANCIA_MIN_M} m: {len(cand)}")
    print(cand["tipo"].value_counts().to_string())
    print(f"Municipios con al menos un candidato: {cand['NMUN'].nunique()} de 21")

    cand.drop(columns="geometry").to_csv(PROCESSED / "candidatos.csv", index=False)

    fig, ax = plt.subplots(figsize=(9, 9))
    secciones.to_crs("EPSG:32628").plot(ax=ax, color="#eeeeee", edgecolor="white", linewidth=0.2)
    for tipo, grupo in cand.groupby("tipo"):
        grupo.plot(ax=ax, color=COLORES[tipo], markersize=10, label=f"{tipo.replace('_', ' ')} ({len(grupo)})")
    ax.set_title(f"Ubicaciones candidatas para nuevos cargadores ({len(cand)})")
    ax.legend(loc="lower left")
    ax.set_axis_off()
    fig.savefig(FIGURAS / "candidatos.png", dpi=150, bbox_inches="tight")
    print(f"\nGuardado en {FIGURAS / 'candidatos.png'}")


if __name__ == "__main__":
    main()
