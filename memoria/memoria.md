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
Decidir dónde instalar *p* puntos de recarga entre un conjunto de ubicaciones candidatas, de forma que la población quede bien servida, es un **problema de localización discreta**: hay un número finito de candidatos, la demanda está concentrada en puntos (las secciones censales, ponderadas por su población) y la calidad del servicio depende de la distancia —aquí, del tiempo en coche— de cada punto de demanda a la instalación abierta más cercana.

**Modelos clásicos.** Según qué se entienda por «buen servicio», la literatura distingue tres familias:

- **p-mediana**: minimizar la distancia total (o media) ponderada por la demanda. Hakimi (1964) introdujo la mediana de un grafo y demostró que existe una solución óptima situada en los vértices; ReVelle y Swain (1970) la formularon como programa lineal entero, que es la formulación que usamos en el apartado 4. Es un modelo de **eficiencia**: optimiza el promedio.
- **p-centro**: minimizar la distancia máxima, es decir, el peor caso. Tiene su origen en el «centro absoluto» del mismo trabajo de Hakimi (1964). Es un modelo de **equidad** extrema.
- **Cobertura máxima** (Church y ReVelle, 1974): maximizar la demanda situada a menos de un umbral *T* de alguna instalación. Es el criterio natural cuando existe un estándar de servicio («un cargador a menos de 10 minutos»).

En este trabajo usamos la p-mediana como modelo principal y la cobertura máxima como segundo criterio, y estudiamos el compromiso entre ambos (apartado 8.3).

**Complejidad.** Kariv y Hakimi (1979) demostraron que la p-mediana en un grafo general es NP-difícil. Para nuestro tamaño (294 candidatos), con *p* = 10 hay del orden de 10¹⁷ soluciones posibles, de modo que la enumeración es inviable. La programación entera sí resuelve nuestras instancias de forma exacta (apartado 8.1), pero el tiempo crece rápidamente con el tamaño, y eso justifica estudiar heurísticas.

**Métodos heurísticos.** La heurística de intercambio de vértices de Teitz y Bart (1968) —cerrar una instalación abierta y abrir una cerrada mientras mejore el coste— sigue siendo la referencia de búsqueda local para la p-mediana. Su limitación es que se detiene en el primer óptimo local. Las metaheurísticas tratan de escapar de esos óptimos locales; la revisión de Mladenović, Brimberg, Hansen y Moreno-Pérez (2007) recoge su aplicación a la p-mediana (recocido simulado, búsqueda tabú, algoritmos genéticos, búsqueda de vecindad variable, entre otras) y señala que la estructura de vecindario y la búsqueda local son claves en su rendimiento. En concreto:

- El **recocido simulado** (Kirkpatrick, Gelatt y Vecchi, 1983) acepta empeoramientos con una probabilidad que decrece con una «temperatura». Murray y Church (1996) lo aplicaron a la p-mediana y a la cobertura máxima y lo compararon con una heurística de intercambio.
- Los **algoritmos genéticos** (Holland, 1975) hacen evolucionar una población de soluciones mediante selección, cruce y mutación. Alp, Erkut y Drezner (2003) propusieron uno específico para la p-mediana cuyo cruce parte de la unión de las instalaciones de los dos padres; con él obtuvieron soluciones a menos de un 0,1 % del óptimo en el 85 % de sus 80 problemas de prueba.

**Aplicación a puntos de recarga.** Los modelos de localización se han usado para planificar redes de recarga de vehículos eléctricos. Por ejemplo, Frade, Ribeiro, Gonçalves y Antunes (2011) aplicaron un modelo de cobertura máxima para situar cargadores en un barrio de Lisboa. Nuestro trabajo aplica las mismas herramientas a escala insular, sobre la red de carreteras real de Gran Canaria y la población del Censo 2021.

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
Los dos métodos están en `src/metaheuristicas.py`, siguen la forma común del apartado 6 y comparten estas decisiones:

- **Representación**: una solución es el conjunto de los *p* candidatos abiertos. Cada sección se asigna a su cargador abierto más cercano, así que no hace falta representar las variables *x_ij*.
- **Vecino por intercambio**: cerrar un candidato abierto y abrir uno cerrado, ambos elegidos al azar. Mantiene siempre exactamente *p* cargadores y es el mismo movimiento que usa Teitz-Bart, pero muestreado en vez de recorrido entero (con *p* = 10 hay *p*·(294 − *p*) = 2.840 vecinos).
- **Coste de una evaluación**: `coste_pmediana` calcula, para las 582 secciones, el mínimo entre *p* columnas: O(|I|·*p*). Con un presupuesto de *E* evaluaciones, ambos métodos cuestan O(*E*·|I|·*p*); el resto de operaciones (generar vecinos, cruzar) es O(|J|) por paso y no domina.

#### Recocido simulado

```
S ← p candidatos al azar;  c ← coste(S);  mejor ← S
calibración: evaluar 100 vecinos de S → Δ̄ = media de los Δ > 0, Δmin = mínimo de los Δ > 0
T ← −Δ̄ / ln(0,8);   Tf ← −Δmin / ln(0,001);   α ← (Tf / T)^(1 / evaluaciones restantes)
mientras queden evaluaciones:
    S' ← intercambio(S);  Δ ← coste(S') − c
    si Δ ≤ 0  o  aleatorio() < exp(−Δ / T):  S, c ← S', coste(S')
    actualizar mejor
    T ← α · T
devolver mejor
```

| Parámetro | Valor | Justificación |
|---|---|---|
| Temperatura inicial *T₀* | −Δ̄ / ln(0,8) | Al principio se acepta ~80 % de los empeoramientos típicos (exploración). Se calibra con los propios datos, no con un número fijo. |
| Temperatura final *T_f* | −Δmin / ln(0,001) | Al final ni el empeoramiento más pequeño observado se acepta más de un 0,1 % de las veces (búsqueda local pura). |
| Enfriamiento | geométrico, *T* ← α·*T* | α = (*T_f*/*T₀*)^(1/*n*) hace que el enfriamiento ocupe exactamente el presupuesto, sea cual sea `max_evals`. |
| Calibración | 100 evaluaciones | Cuentan dentro del presupuesto (0,5 % de 20.000). |

La elección de *T_f* fue una decisión de diseño importante. En una primera versión, *T_f* se calibraba con la media Δ̄, igual que *T₀*. Pero la media la inflan unos pocos intercambios muy malos (cerrar un cargador que da servicio a mucha población). En pruebas durante el desarrollo, con ese *T_f* un empeoramiento pequeño todavía se aceptaba casi la mitad de las veces al final de la ejecución, y el gap medio era del 4–6 %. Calibrar *T_f* con Δmin lo bajó por debajo del 1 %. En los experimentos, cada ejecución tarda de media entre 1,6 y 1,8 s (apartado 8.2).

#### Algoritmo genético

```
población ← 50 soluciones al azar (evaluadas)
mientras queden evaluaciones:
    nueva ← los 2 mejores (élite, sin reevaluar)
    mientras nueva no esté llena:
        A ← torneo(3);  B ← torneo(3)
        hijo ← cruce_unión(A, B)
        con probabilidad 0,2:  hijo ← intercambio(hijo)
        mientras hijo ya se haya evaluado (máx. 10 veces):  hijo ← intercambio(hijo)
        evaluar(hijo);  añadirlo a nueva
    población ← nueva
devolver el mejor visto
```

| Parámetro | Valor | Justificación |
|---|---|---|
| Población | 50 | Con 20.000 evaluaciones caben unas 400 generaciones. |
| Selección | torneo de 3 | Da más descendencia a los buenos sin eliminar del todo a los malos (diversidad). |
| Cruce | unión | Ver abajo. |
| Mutación | intercambio, prob. 0,2 | Introduce candidatos que no tenía ningún padre. |
| Elitismo | 2 | El mejor coste de la población nunca empeora, y la élite no gasta evaluaciones. |
| Anti-repetidos | hasta 10 intercambios | Evita gastar presupuesto en soluciones ya evaluadas. |

**Por qué no sirve el cruce de un punto.** Con *p* = 5, al cortar los padres [1, 5, 9 | 12, 20] y [5, 7, 8 | 9, 30] y pegar las mitades se obtiene [1, 5, 9, 9, 30]: el 9 aparece dos veces y el hijo solo tiene 4 cargadores distintos, así que no es una solución válida. Además, el orden de la lista no significa nada (es un conjunto), por lo que tampoco lo tiene cortar por una posición.

**Cruce por unión** (inspirado en Alp, Erkut y Drezner, 2003, aunque más sencillo que el suyo): los candidatos que tienen **los dos** padres pasan al hijo, y el resto se elige al azar entre los que tiene **solo uno** de ellos, hasta llegar a *p*. Así el hijo tiene siempre *p* candidatos distintos y todos heredados.

**Evitar los repetidos.** La primera versión no tenía este paso. En pruebas durante el desarrollo, alrededor del 80 % de las evaluaciones correspondían a soluciones ya evaluadas: la población convergía prematuramente, los padres eran casi iguales y el cruce devolvía uno de ellos. Mutar los hijos repetidos hasta que sean nuevos redujo el gap medio con *p* = 20 de un 2,6 % a un 0,5 % (10 semillas).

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
<!-- PENDIENTE (Joel): sustituir las marcas [AG: …] por las cifras del genético cuando Adrián suba results/experimentos.csv con el AG. -->

Todas las cifras de este apartado salen de `results/experimentos.csv` (30 semillas por método y valor de *p*, presupuesto de 20.000 evaluaciones), `data/processed/optimo_pmediana.csv`, `results/indicadores_equidad.csv`, `results/frente_pareto_p10.csv` y `results/comparacion_red_actual.csv`. El gap es la diferencia relativa con el óptimo exacto.

**Qué método funciona mejor.** En nuestras instancias, la **búsqueda local de Teitz-Bart** es el mejor método heurístico:

| Gap medio (%) | Azar | Voraz | BL-azar | BL-voraz | RS | AG |
|---|---|---|---|---|---|---|
| *p* = 10 | 13,95 | 1,70 | 0,12 | **0,00** | 0,13 | [AG: …] |
| *p* = 20 | 21,45 | 3,47 | 0,34 | **0,29** | 0,56 | [AG: …] |
| *p* = 30 | 23,58 | 3,82 | **0,32** | 0,49 | 0,76 | [AG: …] |

- Con *p* = 10, BL-voraz alcanza el óptimo en las 30 ejecuciones y BL-azar en 28. El recocido lo alcanza en 10.
- Con *p* = 20 y *p* = 30, ningún método llega de forma sistemática al óptimo. Aun así, las dos búsquedas locales quedan por delante del recocido. [AG: posición del genético.]
- Todos los métodos de mejora quedan por debajo del 1 % de gap medio. Desde el punto de vista práctico, la diferencia entre ellos es de pocas centésimas de minuto por habitante.

**Por qué gana la búsqueda local aquí.**

- **Tamaño del vecindario.** El vecindario de intercambio tiene *p*·(294 − *p*) soluciones: 2.840 con *p* = 10. Con 20.000 evaluaciones, Teitz-Bart puede recorrerlo entero varias veces y elegir el mejor movimiento. El recocido, en cambio, elige vecinos al azar y gasta parte del presupuesto en aceptar empeoramientos.
- **Forma del problema.** El paisaje de la p-mediana con estos datos parece tener pocos óptimos locales malos: BL-azar, que parte de soluciones aleatorias, llega al óptimo en 28 de 30 ejecuciones con *p* = 10. Cuando la búsqueda local ya casi no se atasca, la capacidad del recocido para escapar de óptimos locales aporta poco y cuesta evaluaciones.
- **Crecimiento con *p*.** Con *p* = 30 el vecindario tiene 7.920 soluciones. La columna `optimo_local` de los experimentos indica que ninguna búsqueda local llega a confirmar un óptimo local con *p* = 30 (frente a todas con *p* = 10): el presupuesto se agota antes. Ahí hay margen para que una metaheurística mejore, pero con este presupuesto el recocido no lo aprovecha: la diferencia con BL-azar crece con *p*, tanto en términos relativos (el gap medio del RS es 1,1, 1,67 y 2,37 veces el de BL-azar para *p* = 10, 20 y 30) como absolutos (de 0,01 a 0,44 puntos). Con un vecindario más grande, muestrear vecinos al azar pierde frente a recorrerlo de forma sistemática.
- **Punto de partida.** La voraz sola queda a un 1,7–3,8 % del óptimo, pero es un buen punto de partida: con *p* = 10, BL-voraz alcanza siempre el óptimo. La línea base aleatoria queda a un 14–24 %, lo que muestra que elegir bien importa mucho.

**Robustez.** El recocido es el método más estable entre ejecuciones: su peor gap es del 0,55 %, 1,41 % y 1,62 % para *p* = 10, 20 y 30. BL-azar puede quedar peor en una mala ejecución (2,06 % de peor gap con *p* = 10), porque depende de la solución inicial. [AG: dispersión del genético.]

**Heurísticas frente al método exacto.** La programación entera da el óptimo garantizado, pero tarda entre 288 y 402 s según *p*. Las heurísticas tardan menos de 3 s de media y quedan a menos de un 1 % del óptimo. Para esta isla y estos tamaños, el método exacto es viable y es la referencia correcta. Las heurísticas serían necesarias con más candidatos, con más secciones (por ejemplo, todo el archipiélago) o para análisis que requieran resolver el problema muchas veces.

**Eficiencia frente a equidad.** Minimizar el tiempo medio no es lo mismo que servir bien a todos:

- Con *p* = 10, la solución de cobertura máxima deja al 90,6 % de la población a menos de 10 minutos de un cargador, frente al 88,0 % de la p-mediana. A cambio, sube el tiempo medio de 5,71 a 6,37 min y el máximo de 35,6 a 56,7 min.
- El frente de Pareto muestra que, para pasar del 88,0 % al 90,6 % de cobertura, el tiempo medio sube de 5,71 a 6,24 min, un 9 % más.

No existe una solución «mejor» en sentido absoluto: depende de qué valore el planificador.

**Comparación con la red actual.**

- Los 48 cargadores existentes (según OSM) dan un tiempo medio de 5,25 min y un 85,6 % de población a menos de 10 min.
- Con el mismo número de cargadores, la localización óptima baja el tiempo medio a 2,99 min (un 43 % menos), sube la cobertura a 10 min al 96,5 % y reduce el percentil 95 de 15,2 a 8,3 min.
- La búsqueda local llega a 3,01 min, muy cerca del óptimo.

Es decir, la red actual está lejos de lo que permitiría una localización optimizada. Con un matiz: OSM no registra ningún cargador en San Bartolomé de Tirajana ni en Ingenio, así que la red real es algo mejor de lo que sale aquí, y la mejora real sería algo menor.

**Limitaciones.**

- **Demanda.** Se aproxima con la población residente del Censo 2021. No refleja quién tiene vehículo eléctrico, los desplazamientos diarios ni la población turística, que en el sur de la isla es muy importante.
- **Tiempos.** Salen de la red de OSM con las velocidades máximas de cada vía, imputadas cuando faltan. No reflejan congestión ni las diferencias horarias.
- **Capacidad.** No se modela: se supone que cada cargador atiende a toda la demanda que le llega. Un modelo con capacidades (p-mediana capacitada) sería más realista.
- **Candidatos.** Solo gasolineras, supermercados y centros comerciales de OSM. Puede haber ubicaciones mejores fuera de esa lista, y la calidad de OSM no es uniforme.
- **Red actual incompleta.** Los 48 cargadores existentes salen de OSM, que no registra ninguno en San Bartolomé de Tirajana ni en Ingenio. La comparación con la red actual es, por tanto, desfavorable para ella.
- **Parámetros de las metaheurísticas.** Se fijaron con una justificación y con pruebas de pocas semillas, no con un ajuste sistemático. Es posible que otra configuración mejore el recocido o el genético. Además, la comparación se hace con el mismo número de evaluaciones, no con el mismo tiempo de cálculo.

## 10. Conclusiones y trabajo futuro
[Pablo]

## 11. Uso de la inteligencia artificial
[Los tres] Cada uno su parte: herramientas, para qué, ejemplos de peticiones, errores detectados y valoración.

### Joel López Guillén

**Herramienta.** Claude Code (aplicación de escritorio, modelo Claude Opus 5.5, de Anthropic), con acceso al repositorio en mi ordenador: podía leer y escribir ficheros, ejecutar Python y git, y buscar en la web.

**Para qué la usé.**

- **Preparar el entorno**: clonar el repositorio, crear el entorno virtual y comprobar que los datos cargaban y que el óptimo de Pablo se reproducía con `src/modelo.py`.
- **Entender antes de programar**: le pedí que me explicara `src/modelo.py`, el recocido simulado y el algoritmo genético aplicados a nuestro problema antes de escribir código.
- **Implementación y tests**: escribió `recocido_simulado` y `algoritmo_genetico` en `src/metaheuristicas.py` y sus tests en `tests/test_metaheuristicas.py`. Primero los tests y después el código.
- **Diagnóstico**: medir por qué cada método quedaba lejos del óptimo, antes de cambiar nada.
- **Memoria**: buscar y verificar las referencias en bases bibliográficas (INFORMS, Springer, PubMed, RePEc, SAGE) y redactar un primer borrador de los apartados 3 y 5.3, que después revisé.
- **Git**: los commits y los pull requests de mi rama.

**Ejemplos de peticiones.**

- «Explícame `src/modelo.py` y los datos» y «explícame el recocido simulado aplicado a este problema antes de programarlo».
- «Prográmalo», tras la explicación, con la condición de seguir la forma común y sacar toda la aleatoriedad de `rng`.
- «Arréglalo», cuando me propuso evitar que el genético evaluara soluciones repetidas.

**Errores detectados.**

- **Recocido**: el primer diseño calibraba la temperatura final con la media de los empeoramientos y quedaba a un 4–6 % del óptimo. Al medir la distribución de los empeoramientos vimos que, al final de la ejecución, un empeoramiento pequeño se seguía aceptando casi la mitad de las veces. Lo corregimos calibrando con el empeoramiento mínimo (apartado 5.3). Antes descartamos otra hipótesis suya: que la causa fuera la temperatura inicial.
- **Genético**: la primera versión era válida pero claramente peor que el recocido. Al contar las evaluaciones, alrededor del 80 % eran soluciones repetidas (convergencia prematura). La corrección fue decisión mía, entre arreglarlo o dejarlo como resultado para la discusión.
- **Comprobaciones**: cada resultado se contrastó con el óptimo exacto de Pablo (ningún método puede bajar de él) y con la línea base aleatoria.
- **Fuentes de los números**: la IA avisó de que algunas cifras de desarrollo no estaban en `results/`, lo que va contra una norma del grupo.

**Valoración.** Me ayudó sobre todo a entender los métodos y a medir antes de cambiar nada: los dos errores más importantes salieron de medir, no de suponer. Aun así, su primer diseño del recocido tenía un fallo que no habría visto sin comparar con el óptimo, así que sus propuestas hay que verificarlas siempre. He revisado el código y el texto para poder explicar cada decisión.

## 12. Referencias

- Alp, O., Erkut, E. y Drezner, Z. (2003). An efficient genetic algorithm for the p-median problem. *Annals of Operations Research*, 122, 21–42. https://doi.org/10.1023/A:1026130003508
- Boeing, G. (2017). OSMnx: New methods for acquiring, constructing, analyzing, and visualizing complex street networks. *Computers, Environment and Urban Systems*, 65, 126–139.
- Church, R. y ReVelle, C. (1974). The maximal covering location problem. *Papers of the Regional Science Association*, 32, 101–118. https://doi.org/10.1007/BF01942293
- Dijkstra, E. W. (1959). A note on two problems in connexion with graphs. *Numerische Mathematik*, 1, 269–271.
- Frade, I., Ribeiro, A., Gonçalves, G. y Antunes, A. P. (2011). Optimal location of charging stations for electric vehicles in a neighborhood in Lisbon, Portugal. *Transportation Research Record*, 2252, 91–98. https://doi.org/10.3141/2252-12
- Haimes, Y. Y., Lasdon, L. S. y Wismer, D. A. (1971). On a bicriterion formulation of the problems of integrated system identification and system optimization. *IEEE Transactions on Systems, Man, and Cybernetics*, SMC-1(3), 296–297.
- Hakimi, S. L. (1964). Optimum locations of switching centers and the absolute centers and medians of a graph. *Operations Research*, 12(3), 450–459. https://doi.org/10.1287/opre.12.3.450
- Holland, J. H. (1975). *Adaptation in Natural and Artificial Systems*. University of Michigan Press.
- Instituto Nacional de Estadística. *Censo de Población y Viviendas 2021: indicadores por sección censal* y *cartografía de secciones censales 2021*. https://www.ine.es/censos2021/ (consultado el 10 de octubre de 2026).
- Kariv, O. y Hakimi, S. L. (1979). An algorithmic approach to network location problems. II: The p-medians. *SIAM Journal on Applied Mathematics*, 37(3), 539–560. https://doi.org/10.1137/0137041
- Kirkpatrick, S., Gelatt, C. D. y Vecchi, M. P. (1983). Optimization by simulated annealing. *Science*, 220(4598), 671–680. https://doi.org/10.1126/science.220.4598.671
- Mladenović, N., Brimberg, J., Hansen, P. y Moreno-Pérez, J. A. (2007). The p-median problem: A survey of metaheuristic approaches. *European Journal of Operational Research*, 179(3), 927–939. https://doi.org/10.1016/j.ejor.2005.05.034
- Murray, A. T. y Church, R. L. (1996). Applying simulated annealing to location-planning models. *Journal of Heuristics*, 2(1), 31–53. https://doi.org/10.1007/BF00226292
- OpenStreetMap contributors (2026). *OpenStreetMap*. Datos con licencia ODbL. https://www.openstreetmap.org
- ReVelle, C. S. y Swain, R. W. (1970). Central facilities location. *Geographical Analysis*, 2(1), 30–42.
- Teitz, M. B. y Bart, P. (1968). Heuristic methods for estimating the generalized vertex median of a weighted graph. *Operations Research*, 16(5), 955–961. https://doi.org/10.1287/opre.16.5.955
