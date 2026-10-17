"""Mapa de densidad de población por sección censal en Gran Canaria.

Entrada: data/processed/secciones_gc.gpkg (generado por 01_poblacion.py)
Salida:  figures/densidad_poblacion.png
"""

from pathlib import Path

import geopandas as gpd
import matplotlib.pyplot as plt
from matplotlib.colors import LogNorm

RAIZ = Path(__file__).resolve().parents[1]
FIGURAS = RAIZ / "figures"

# UTM 28N: coordenadas en metros, así el área sale en m².
gc = gpd.read_file(RAIZ / "data" / "processed" / "secciones_gc.gpkg").to_crs("EPSG:32628")
gc["densidad"] = gc["poblacion"] / (gc.area / 1e6)  # hab/km²

print("Densidad (hab/km²):")
print(gc["densidad"].describe(percentiles=[0.1, 0.5, 0.9]).round(0).to_string())

fig, ax = plt.subplots(figsize=(9, 9))
gc.plot(
    column="densidad", cmap="viridis", norm=LogNorm(vmin=1, vmax=gc["densidad"].max()),
    linewidth=0.1, edgecolor="white", legend=True, ax=ax,
    legend_kwds={"label": "Habitantes por km² (escala logarítmica)", "shrink": 0.6},
)
# Límites de municipio encima, para orientarse.
gc.dissolve("NMUN").boundary.plot(ax=ax, color="black", linewidth=0.5)

habitantes = f"{int(gc['poblacion'].sum()):,}".replace(",", ".")
ax.set_title(f"Gran Canaria: {len(gc)} secciones censales, {habitantes} habitantes (Censo 2021)")
ax.set_axis_off()

FIGURAS.mkdir(exist_ok=True)
fig.savefig(FIGURAS / "densidad_poblacion.png", dpi=150, bbox_inches="tight")
print(f"\nGuardado en {FIGURAS / 'densidad_poblacion.png'}")
