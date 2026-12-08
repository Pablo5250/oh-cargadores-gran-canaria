# Localización óptima de puntos de recarga de vehículos eléctricos en Gran Canaria

Proyecto de **Optimización y Heurística** (Grado en Ciencia e Ingeniería de Datos, ULPGC, curso 2026-27). Es la propuesta **D4**, localización óptima de instalaciones.

**Autores:** Pablo Castillo Garcerá, Adrián Rodríguez Pérez y Joel López Guillén.

> Si se instalan *p* puntos de recarga nuevos en Gran Canaria, ¿dónde deben ponerse para dar el mejor servicio a la población?

La memoria completa está en [`memoria/memoria.pdf`](memoria/memoria.pdf) (y su texto fuente en [`memoria/memoria.md`](memoria/memoria.md)).

## Qué se ha hecho

- **Datos reales y abiertos**: población de las 582 secciones censales (INE, Censo 2021; 856.137 habitantes), 294 ubicaciones candidatas (gasolineras, supermercados y centros comerciales de OpenStreetMap) y una matriz de tiempos en coche calculada sobre la red de carreteras (7.303 km).
- **Dos modelos**: la **p-mediana**, que minimiza el tiempo medio hasta el cargador más cercano, y la **cobertura máxima**, que maximiza la población con un cargador a 10 minutos o menos.
- **Óptimos exactos** con programación lineal entera (PuLP + HiGHS).
- **Cinco métodos aproximados de implementación propia**: búsqueda aleatoria, voraz, búsqueda local de Teitz y Bart, recocido simulado y algoritmo genético. Se comparan con el mismo presupuesto, 30 semillas y tests no paramétricos.
- **Extensión**: el frente de Pareto entre eficiencia y equidad (método de la ε-restricción) y una comparación con la red de cargadores actual.

## Resultados principales

| | *p* = 10 | *p* = 20 | *p* = 30 |
|---|---|---|---|
| Óptimo de la p-mediana (tiempo medio por habitante) | 5,71 min | 4,27 min | 3,63 min |
| Óptimo de la cobertura máxima (población a ≤ 10 min) | 90,6 % | 96,4 % | 97,7 % |
| Gap medio de la búsqueda local (BL-voraz / BL-azar) | 0,00 / 0,12 % | 0,29 / 0,34 % | 0,49 / 0,32 % |
| Gap medio del recocido simulado / algoritmo genético | 0,13 / 0,18 % | 0,56 / 0,67 % | 0,76 / 1,05 % |

- **La búsqueda local es el mejor método aproximado**: alcanza el óptimo en las 30 ejecuciones con *p* = 10, tarda menos de medio segundo y es significativamente mejor que el recocido y el genético.
- **Eficiencia y equidad están en conflicto**: la cobertura máxima cubre más población, pero con *p* = 10 deja La Aldea de San Nicolás a casi una hora del cargador más cercano.
- **Con los mismos 48 cargadores que registra OpenStreetMap, bien colocados, el tiempo medio bajaría un 43 %**. OSM no registra cargadores en Maspalomas ni en Ingenio, así que la red real es algo mejor de lo que indica esta comparación.

## Instalación

Requiere Python 3.12 o superior (probado con Python 3.12 y 3.14).

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows   (Linux/macOS: source .venv/bin/activate)
pip install -r requirements.txt
```

## Cómo reproducirlo

Los scripts se ejecutan en orden. Los datos procesados (`data/processed/`) ya están en el repositorio, así que **para reproducir los resultados basta con ejecutar desde el 07**. Los scripts 01 a 06 vuelven a descargar y preparar los datos, y necesitan conexión a internet.

| Script | Qué hace | Tiempo aprox. |
|---|---|---|
| `01_poblacion.py` | Población por sección censal (INE) | 1 min |
| `02_mapa_poblacion.py` | Mapa de densidad de población | segundos |
| `03_cargadores.py` | Cargadores existentes (OpenStreetMap) | segundos |
| `04_candidatos.py` | Ubicaciones candidatas (OpenStreetMap) | 1 min |
| `05_red_carreteras.py` | Red de carreteras (OSMnx) | unos minutos |
| `06_matriz_tiempos.py` | Matriz de tiempos 582 × 294 | 20 s |
| `07_soluciones_aleatorias.py` | Línea base al azar | segundos |
| `08_pmediana_exacta.py [p ...]` | Óptimo exacto de la p-mediana | 5–7 min por *p* |
| `09_cobertura_exacta.py` | Óptimo exacto de la cobertura máxima | segundos |
| `10_experimentos.py` | Todos los métodos, 30 semillas, *p* = 10, 20 y 30 | unos 9 min |
| `11_eficiencia_equidad.py` | Indicadores de equidad y frente de Pareto | unos 30 min |
| `12_graficas.py` | Gráficas y tests estadísticos | segundos |
| `13_red_actual.py` | Comparación con la red de cargadores actual | 1 min |
| `14_memoria_pdf.py` | Genera `memoria/memoria.pdf` (necesita Google Chrome) | segundos |
| `15_relajacion_lineal.py` | Relajación lineal de la p-mediana frente al óptimo entero | unos 45 min |
| `16_sensibilidad_umbral.py` | Cobertura máxima con umbrales de 5, 10, 15 y 20 min | segundos |

```bash
python scripts/10_experimentos.py
```

Pruebas automáticas:

```bash
python -m pytest tests
```

## Estructura

```
scripts/   scripts numerados (datos, modelos exactos, experimentos y extensiones)
src/       modelo.py (función objetivo e indicadores), exacto.py, heuristicas.py,
           metaheuristicas.py, red.py
tests/     pruebas de las metaheurísticas
data/      raw/ (descargas, no se suben) y processed/ (datos listos para usar)
results/   resultados en CSV
figures/   figuras
memoria/   memoria del proyecto
```

## Datos y licencias

| Dato | Fuente | Licencia |
|---|---|---|
| Población y secciones censales | INE, Censo de Población y Viviendas 2021 | Reutilización libre citando al INE |
| Candidatos, cargadores y red de carreteras | © colaboradores de OpenStreetMap | ODbL |

## Uso de inteligencia artificial

Los tres autores han usado asistentes de IA para programar, revisar y redactar. Cada uno lo declara en detalle (herramientas, para qué, ejemplos de peticiones y errores detectados) en el **apartado 11 de la memoria**.
