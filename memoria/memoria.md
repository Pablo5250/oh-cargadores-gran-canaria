# Localización óptima de puntos de recarga de vehículos eléctricos en Gran Canaria

**Autores:** Pablo Castillo Garcerá, Adrián Rodríguez Pérez, Joel López Guillén
**Asignatura:** Optimización y Heurística · Grado en Ciencia e Ingeniería de Datos · ULPGC · Curso 2026-27

<!--
Instrucciones para el grupo (borrar al final):
- Cada uno escribe SOLO en sus apartados (marcados con [Responsable]), en su rama, y abre un PR.
- Números y figuras: siempre sacados de results/, data/processed/ o figures/ (nada inventado).
- Referencias: solo reales y consultadas. Se añaden al apartado 12 con el mismo formato.
- Figuras: ![Pie de figura](../figures/nombre.png)
- Plazo de los apartados de Adrián y Joel: jueves 3 de diciembre.
-->

## 1. Resumen
[Pablo] Menos de 300 palabras.

## 2. Introducción y motivación

El vehículo eléctrico solo es una alternativa real si quien lo conduce tiene un punto de recarga a una distancia razonable. En una isla como Gran Canaria esta cuestión tiene dos particularidades. Por un lado, la población está muy concentrada: el noreste (Las Palmas de Gran Canaria, Telde, Arucas) y la franja del sureste (Ingenio, Agüimes, Santa Lucía de Tirajana) reúnen a la mayoría de los habitantes. Por otro, el interior es montañoso y está atravesado por barrancos, de modo que dos puntos cercanos en línea recta pueden estar a mucho tiempo por carretera. Decidir **dónde** instalar los cargadores no es, por tanto, una cuestión menor: una mala ubicación deja a parte de la población lejos del servicio aunque el número de cargadores sea alto.

Este proyecto aborda esa decisión como un problema de optimización:

> *Si se instalan p puntos de recarga nuevos en Gran Canaria, ¿dónde deben ubicarse para dar el mejor servicio a la población?*

Es un problema de localización de instalaciones (propuesta D4 del catálogo de la asignatura): se elige un subconjunto de ubicaciones entre un conjunto de candidatas para que la población quede lo mejor atendida posible. "Lo mejor atendida" admite varias lecturas, y en el trabajo se estudian dos: minimizar el tiempo medio de viaje de la población hasta su cargador más cercano (eficiencia) y maximizar la población que tiene un cargador a menos de un tiempo dado (cobertura).

El trabajo se ha hecho con datos reales y abiertos: la población por sección censal del Censo 2021 del INE, la red de carreteras y los puntos de interés de OpenStreetMap, y tiempos de viaje calculados sobre esa red. Las aportaciones son:

1. Un modelo completo del problema para Gran Canaria: 582 secciones censales, 294 ubicaciones candidatas y la matriz de tiempos en coche entre ellas.
2. La resolución exacta de la p-mediana y de la cobertura máxima mediante programación lineal entera, que sirve de referencia.
3. La implementación propia y la comparación rigurosa de cinco métodos aproximados (búsqueda aleatoria, heurística voraz, búsqueda local de Teitz y Bart, recocido simulado y algoritmo genético) con el mismo presupuesto, 30 semillas y tests estadísticos.
4. Una extensión que estudia el conflicto entre eficiencia y equidad mediante el frente de Pareto obtenido con el método de la ε-restricción.
5. Una comparación con la red de cargadores existente según OpenStreetMap.

El resto de la memoria se organiza así: el apartado 3 repasa el estado del arte; el 4 presenta la formulación matemática; el 5 describe los métodos; el 6, la implementación; el 7, los datos; el 8 recoge los experimentos y resultados; el 9 los discute; el 10 resume las conclusiones; y el 11 describe el uso de la inteligencia artificial en el proyecto.

## 3. Descripción del problema y estado del arte
[Joel] Problemas de localización (p-mediana, cobertura máxima, p-centro), métodos exactos y heurísticos de la literatura, aplicaciones a puntos de recarga.

## 4. Formulación matemática

### 4.1 Datos del modelo

| Símbolo | Significado | Valor en Gran Canaria |
|---|---|---|
| $I$ | Secciones censales (puntos de demanda) | 582 |
| $w_i$ | Población de la sección $i$ | Censo 2021; $W = \sum_i w_i = 856.137$ |
| $J$ | Ubicaciones candidatas | 294 |
| $t_{ij}$ | Minutos en coche desde la sección $i$ hasta el candidato $j$ | Matriz $582 \times 294$ (apartado 7) |
| $p$ | Número de cargadores que se instalan | 10, 20, 30 (y 48 en el apartado 8.4) |
| $T$ | Umbral de cobertura | 10 minutos |

Cada sección se representa por su centroide, y su población se concentra en ese punto.

### 4.2 p-mediana (eficiencia)

**Variables de decisión.** $y_j \in \{0,1\}$ vale 1 si se instala un cargador en el candidato $j$; $x_{ij} \in [0,1]$ es la fracción de la población de la sección $i$ que usa el cargador $j$.

$$
\min \; \frac{1}{W}\sum_{i \in I}\sum_{j \in J} w_i\, t_{ij}\, x_{ij}
$$

sujeto a

$$
\sum_{j \in J} x_{ij} = 1 \quad \forall i \in I \qquad \text{(cada sección es atendida)}
$$
$$
x_{ij} \le y_j \quad \forall i \in I,\; j \in J \qquad \text{(solo por cargadores instalados)}
$$
$$
\sum_{j \in J} y_j = p \qquad \text{(se instalan exactamente } p\text{)}
$$
$$
y_j \in \{0,1\},\quad 0 \le x_{ij} \le 1.
$$

El objetivo es el **tiempo medio por habitante** hasta su cargador. No hace falta exigir que $x_{ij}$ sea binaria: fijados los cargadores abiertos ($y$), el mínimo se alcanza asignando cada sección entera a su cargador abierto más cercano, así que la solución óptima es entera de todos modos. Por la misma razón, una solución queda determinada por el conjunto $S \subseteq J$ de los $p$ candidatos abiertos, y su coste es

$$
f(S) = \frac{1}{W}\sum_{i \in I} w_i \min_{j \in S} t_{ij},
$$

que es la función que evalúan todos los métodos aproximados del apartado 5.

### 4.3 Cobertura máxima (cobertura)

Sea $N_i = \{\, j \in J : t_{ij} \le T \,\}$ el conjunto de candidatos a $T$ minutos o menos de la sección $i$, y $z_i \in [0,1]$ la indicadora de que la sección $i$ queda cubierta:

$$
\max \; \frac{1}{W}\sum_{i \in I} w_i\, z_i
\quad \text{s.a.} \quad
z_i \le \sum_{j \in N_i} y_j \;\; \forall i \in I, \qquad
\sum_{j \in J} y_j = p, \qquad
y_j \in \{0,1\},\; 0 \le z_i \le 1.
$$

Una sección cuenta como cubierta solo si hay algún cargador instalado en $N_i$. Lo que queda por encima del umbral no cuenta, esté a 11 minutos o a 50. Las secciones con $N_i = \emptyset$ no se pueden cubrir con ninguna elección y no entran en el modelo.

### 4.4 Eficiencia frente a equidad: ε-restricción

Para estudiar el conflicto entre los dos objetivos se usa el método de la ε-restricción: se minimiza el tiempo medio (4.2) añadiendo como restricción que la población cubierta a $T$ minutos sea al menos una fracción $\varepsilon$:

$$
\sum_{i \in I} w_i\, z_i \;\ge\; \varepsilon\, W, \qquad z_i \le \sum_{j \in N_i} y_j \;\; \forall i \in I .
$$

Resolviéndolo para varios valores de $\varepsilon$, entre la cobertura que alcanza la p-mediana y la máxima posible, se obtienen soluciones óptimas de Pareto: no se puede mejorar un objetivo sin empeorar el otro.

### 4.5 Tipo de problema

- **Discreto**: las decisiones son binarias ($y_j$). Es un problema de **programación lineal entera** (mixta, porque $x_{ij}$ y $z_i$ son continuas).
- **Lineal**: el objetivo y las restricciones son lineales en las variables. La función $f(S)$ de los métodos aproximados no es lineal en $S$, pero el modelo entero equivalente sí lo es.
- **Con restricciones** y **determinista**: población y tiempos se tratan como datos conocidos.
- **NP-difícil**: la p-mediana en un grafo general es NP-difícil (Kariv y Hakimi, 1979). El número de soluciones posibles es $\binom{294}{p}$: unas $1{,}1\cdot 10^{18}$ para $p=10$, $4{,}9 \cdot 10^{30}$ para $p=20$ y $9{,}2 \cdot 10^{40}$ para $p=30$. Recorrerlas todas no es viable.
- **Tamaño del modelo entero** de la p-mediana: 294 variables binarias, $582 \times 294 = 171.108$ variables continuas $x_{ij}$ y $582 + 171.108 + 1 = 171.691$ restricciones. La cobertura máxima es mucho más pequeña: 294 binarias y hasta 582 continuas.

## 5. Métodos
### 5.1 Métodos exactos: programación lineal entera
[Pablo]
### 5.2 Línea base aleatoria, heurística voraz y búsqueda local (Teitz-Bart)
[Adrián] Pseudocódigo, parámetros, complejidad y justificación.
### 5.3 Recocido simulado y algoritmo genético
[Joel] Pseudocódigo, parámetros, complejidad y justificación.

## 6. Implementación
[Pablo] Organización del repositorio, forma común de los métodos, decisiones de diseño y dificultades.

## 7. Datos

Todos los datos son abiertos y se obtienen con los scripts `scripts/01` a `scripts/06`, que guardan las descargas originales en `data/raw/` (no se suben al repositorio) y el resultado procesado en `data/processed/`.

| Dato | Fuente | Licencia | Script |
|---|---|---|---|
| Población por sección censal | INE, Censo de Población y Viviendas 2021, indicadores por sección (columna `t1_1`) | Reutilización libre citando al INE | `01_poblacion.py` |
| Polígonos de las secciones censales 2021 | INE, servicio OGC API Features | Reutilización libre citando al INE | `01_poblacion.py` |
| Puntos de recarga existentes | OpenStreetMap (`amenity=charging_station`), Overpass API | ODbL | `03_cargadores.py` |
| Ubicaciones candidatas | OpenStreetMap (`amenity=fuel`, `shop=supermarket`, `shop=mall`), Overpass API | ODbL | `04_candidatos.py` |
| Red de carreteras | OpenStreetMap, descargada con OSMnx (Boeing, 2017) | ODbL | `05_red_carreteras.py` |
| Matriz de tiempos | Calculada sobre la red | — | `06_matriz_tiempos.py` |

### 7.1 Población

Se descargan los polígonos de las secciones censales de 2021 dentro de un rectángulo que contiene solo Gran Canaria y se cruzan con el censo por el código de sección (`CUSEC`). Se usa la cartografía de 2021, y no una más reciente, para que las secciones coincidan con las del censo. El servicio del INE mezcla polígonos de distrito y de sección, así que se descartan los de distrito; si no, la población se contaría dos veces.

Resultado: **582 secciones, los 21 municipios de la isla y 856.137 habitantes**, que coincide con la población oficial de Gran Canaria en 2021. La mediana es de unas 1.400 personas por sección. La sección menos poblada tiene un solo habitante: está en la zona industrial de Arinaga (Agüimes), y el dato es correcto.

La densidad varía enormemente: la mediana es de 6.404 hab/km², pero va de menos de 10 hab/km² en la cumbre y el oeste a más de 10.000 en la capital (figura `densidad_poblacion.png`).

![Densidad de población por sección censal](../figures/densidad_poblacion.png)

### 7.2 Ubicaciones candidatas

Un candidato debe ser un lugar donde el vehículo ya permanece aparcado un tiempo y donde hay conexión eléctrica: **gasolineras, supermercados y centros comerciales**. En bruto hay 565 (173 gasolineras, 341 supermercados y 51 centros comerciales). Los aparcamientos se descartaron: hay 1.547 de acceso público, muy heterogéneos (desde solares para pocos coches hasta grandes aparcamientos) y casi siempre junto a algún candidato de los anteriores.

Los candidatos a menos de **300 m** entre sí se fusionan en uno, con prioridad centro comercial > gasolinera > supermercado, porque para el conductor son el mismo lugar. Así quedan **294 candidatos** (137 gasolineras, 115 supermercados y 42 centros comerciales), con al menos uno en cada municipio.

![Ubicaciones candidatas](../figures/candidatos.png)

### 7.3 Red de carreteras y matriz de tiempos

La red para coche se descarga con OSMnx y se conserva su componente **fuertemente conexa**, para que desde cualquier cruce se pueda llegar a cualquier otro respetando los sentidos únicos: **23.025 cruces, 46.425 tramos y 7.303 km**. Cada tramo lleva su tiempo de recorrido, calculado con su velocidad máxima. Solo el 28 % de los tramos la tiene en OpenStreetMap; para el resto, OSMnx usa la media de los tramos del mismo tipo de vía.

Para la matriz, cada centroide de sección y cada candidato se enganchan a su cruce más cercano, y ese tramo se recorre a 30 km/h (la mediana de la distancia a la red es de 56 m para los centroides y 39 m para los candidatos). El tiempo hasta cada candidato se calcula con el algoritmo de Dijkstra (Dijkstra, 1959), lanzado desde cada candidato sobre el grafo invertido: así una ejecución por candidato da el tiempo desde todas las secciones respetando los sentidos únicos. El resultado es una matriz de **582 × 294 tiempos**, que se calcula en unos 20 segundos.

**Validación.** Los tiempos se compararon con trayectos conocidos desde Triana (Las Palmas de Gran Canaria): Maspalomas, 34 min; Telde, 13 min; Tejeda, 48 min. Son valores coherentes con los reales sin tráfico. El caso de Tejeda justifica usar la red: está más cerca que Maspalomas en línea recta (23 km frente a 42), pero se tarda 14 minutos más por las carreteras de montaña.

### 7.4 Cargadores existentes

OpenStreetMap registra **48 puntos de recarga** en la isla. Solo se usan para comparar la red actual con las soluciones optimizadas (apartado 8.4), no como dato del modelo.

### 7.5 Limitaciones de los datos

- **Cargadores incompletos.** OpenStreetMap no registra ningún punto de recarga en San Bartolomé de Tirajana (Maspalomas, Playa del Inglés) ni en Ingenio, algo muy improbable en la realidad. La misma zona sí tiene supermercados, gasolineras y centros comerciales en OSM, así que el hueco afecta solo a los cargadores.
- **Velocidades imputadas** en el 72 % de los tramos y **tiempos sin tráfico**: las horas punta no están representadas.
- **Población residente** del censo: no incluye la población turística, muy relevante en el sur.
- **Centroides**: toda la población de una sección se sitúa en un punto, lo que es una aproximación en las secciones grandes del interior (hasta 3 km del centroide a la carretera).

No hay aprendizaje a partir de datos, así que no se usan particiones de entrenamiento y test.

## 8. Experimentación y resultados
### 8.1 Soluciones exactas
[Pablo]
### 8.2 Comparación de métodos
[Adrián] Diseño experimental, tablas, convergencia, cajas y test de Wilcoxon.
### 8.3 Extensión: eficiencia frente a equidad
[Pablo]
### 8.4 Comparación con la red de cargadores actual
[Pablo]

## 9. Discusión
[Joel] Qué método funciona mejor, cuándo y por qué; limitaciones.

## 10. Conclusiones y trabajo futuro
[Pablo]

## 11. Uso de la inteligencia artificial
[Los tres] Cada uno su parte: herramientas, para qué, ejemplos de peticiones, errores detectados y valoración.

## 12. Referencias

- Boeing, G. (2017). OSMnx: New methods for acquiring, constructing, analyzing, and visualizing complex street networks. *Computers, Environment and Urban Systems*, 65, 126–139.
- Church, R. y ReVelle, C. (1974). The maximal covering location problem. *Papers of the Regional Science Association*, 32(1), 101–118.
- Dijkstra, E. W. (1959). A note on two problems in connexion with graphs. *Numerische Mathematik*, 1, 269–271.
- Haimes, Y. Y., Lasdon, L. S. y Wismer, D. A. (1971). On a bicriterion formulation of the problems of integrated system identification and system optimization. *IEEE Transactions on Systems, Man, and Cybernetics*, SMC-1(3), 296–297.
- Hakimi, S. L. (1964). Optimum locations of switching centers and the absolute centers and medians of a graph. *Operations Research*, 12(3), 450–459.
- Instituto Nacional de Estadística. *Censo de Población y Viviendas 2021: indicadores por sección censal* y *cartografía de secciones censales 2021*. https://www.ine.es/censos2021/ (consultado el 10 de octubre de 2026).
- Kariv, O. y Hakimi, S. L. (1979). An algorithmic approach to network location problems. II: The p-medians. *SIAM Journal on Applied Mathematics*, 37(3), 539–560.
- OpenStreetMap contributors (2026). *OpenStreetMap*. Datos con licencia ODbL. https://www.openstreetmap.org
