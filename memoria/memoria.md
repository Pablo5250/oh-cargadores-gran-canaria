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

Los tres métodos están en `src/heuristicas.py` y siguen la forma común del apartado 6: reciben la población $w$, la matriz $t$, el número de cargadores $p$, un generador aleatorio `rng` y un presupuesto `max_evals`, y devuelven los $p$ candidatos abiertos, su coste, las evaluaciones usadas y el historial del mejor coste. Una solución es el conjunto $S$ de los $p$ candidatos abiertos (apartado 4.2), y su coste $f(S)$ se calcula **siempre** con `coste_pmediana` de `src/modelo.py`. Cada llamada cuenta como una evaluación, y ningún método calcula el coste por su cuenta: así el presupuesto significa lo mismo para todos. Una evaluación cuesta $O(|I|\cdot p)$, porque para cada sección se busca el mínimo entre $p$ columnas de $t$.

#### Línea base: búsqueda aleatoria

```
mejor ← ninguna
repetir max_evals veces:
    S ← p candidatos al azar, sin repetición
    si f(S) < f(mejor):  mejor ← S
devolver mejor
```

Es la referencia mínima: un método solo aporta algo si la supera con el mismo presupuesto. Se diferencia del script `07_soluciones_aleatorias.py`, que generaba 1.000 soluciones, en que gasta las 20.000 evaluaciones de los demás métodos. Coste: $O(E\cdot|I|\cdot p)$ con $E$ = `max_evals`.

#### Heurística voraz de adición

Es la heurística de adición clásica de los problemas de localización (Kuehn y Hamburger, 1963): se empieza sin cargadores y se abren de uno en uno, eligiendo siempre el que más reduce el coste.

```
S ← ∅
para k = 1, …, p:
    para cada candidato j ∉ S:  evaluar f(S ∪ {j})
    S ← S ∪ {j*},  con j* el de menor coste   (empates al azar con rng)
devolver S
```

El paso $k$ prueba los $|J|-(k-1)$ candidatos cerrados, así que en total hace $\sum_{k=0}^{p-1}(|J|-k) = p\,|J| - p(p-1)/2$ evaluaciones: **2.895 para $p=10$, 5.690 para $p=20$ y 8.385 para $p=30$**, siempre por debajo del presupuesto. El coste total es $O(p\cdot|J|)$ evaluaciones, es decir, $O(p^2\cdot|J|\cdot|I|)$ operaciones.

Decisiones de diseño:

- **Determinista.** `rng` solo deshace empates entre candidatos con el mismo coste, y con nuestros datos no se ha dado ninguno: con todas las semillas se obtiene la misma solución, y por eso en el apartado 8.2 sus 30 ejecuciones son idénticas.
- **Historial.** Las primeras evaluaciones corresponden a soluciones incompletas, con menos de $p$ cargadores. Se guardan igualmente: como abrir un cargador más nunca empeora el coste, la curva baja siempre y termina en el coste final. Por eso la voraz entra en la figura de convergencia con gaps superiores al 100 %.
- **Presupuesto insuficiente.** Si `max_evals` no alcanza para los $p$ pasos, los cargadores que faltan se eligen al azar y se reserva una evaluación para calcular el coste de esa solución. Con 20.000 evaluaciones no ocurre nunca.

Su limitación es que nunca cierra un cargador ya abierto. Los primeros se eligen para dar servicio a toda la isla con muy pocos puntos y, cuando hay más cargadores, esas posiciones dejan de ser las mejores. Por eso su gap crece con $p$ (apartado 8.2).

#### Búsqueda local por intercambio (Teitz y Bart, 1968)

La vecindad de una solución $S$ son todas las soluciones que se obtienen cerrando un cargador abierto $i$ y abriendo uno cerrado $j$:

$$
N(S) = \{\, S \setminus \{i\} \cup \{j\} \;:\; i \in S,\; j \notin S \,\}, \qquad |N(S)| = p\,(|J|-p),
$$

es decir, 2.840 vecinos para $p=10$, 5.480 para $p=20$ y 7.920 para $p=30$. Una solución sin ningún vecino mejor es un **óptimo local**, que no tiene por qué ser el óptimo global.

```
S ← solución inicial;  c ← f(S)
repetir:
    hubo_mejora ← falso
    para cada candidato j ∉ S, en orden aleatorio (rng):
        si quedan menos de p evaluaciones:  devolver S
        evaluar f(S \ {i} ∪ {j}) para cada i ∈ S            (p evaluaciones)
        si el menor de esos p costes < c − 10⁻¹²:
            S ← S \ {i*} ∪ {j};  c ← ese coste;  hubo_mejora ← verdadero
hasta dar una vuelta completa sin mejora                      (óptimo local)
devolver S
```

**Primera mejora frente a mejor mejora.** Con *mejor mejora* se evalúa toda la vecindad antes de cada movimiento, lo que cuesta 2.840 evaluaciones con $p=10$ y 7.920 con $p=30$. Partiendo de la voraz con $p=30$ quedan 20.000 − 8.385 = 11.615 evaluaciones, que no llegan ni para dos movimientos. Por eso se usa **primera mejora**, siguiendo el esquema original de Teitz y Bart: para cada candidato $j$ se elige el mejor de los $p$ cargadores que puede sustituir, y el cambio se aplica en cuanto mejora el coste, sin mirar el resto de la vecindad. Así se hacen muchos movimientos con el mismo presupuesto.

Otras decisiones:

- **Orden aleatorio.** Los candidatos cerrados se recorren en un orden distinto en cada vuelta, generado con `rng`. Así cada semilla puede llegar a un óptimo local distinto, incluso partiendo siempre de la voraz.
- **Tolerancia de $10^{-12}$.** Solo se acepta un cambio que baje el coste al menos esa cantidad. Sin tolerancia, dos soluciones con el mismo coste real podrían diferir en $10^{-16}$ por el redondeo, y la búsqueda podría alternar entre ellas sin fin.
- **Criterio de parada.** La búsqueda termina tras una vuelta completa sin cambios, porque entonces se han evaluado todos los vecinos y se ha comprobado que la solución es un óptimo local (la función lo indica con `optimo_local`). También termina si no quedan $p$ evaluaciones para probar otro candidato. Al llegar a un óptimo local no vuelve a empezar desde otra solución: eso sería otro método (multiarranque).
- **Solución inicial.** Con `inicial=None` se parte de $p$ candidatos al azar (**BL-azar**). Con `inicial="voraz"` se ejecuta primero la voraz (**BL-voraz**), y sus evaluaciones cuentan dentro del presupuesto, para que la comparación sea justa.
- **Sin evaluación incremental.** Whitaker (1983) propone actualizar las distancias de forma incremental para evaluar un intercambio mucho más rápido. No se ha usado porque exige calcular el coste fuera de `coste_pmediana`, y entonces una evaluación de la búsqueda local no costaría lo mismo que una de los demás métodos.

**Complejidad.** Una vuelta completa cuesta $p(|J|-p)$ evaluaciones, es decir, $O(p^2\cdot|J|\cdot|I|)$ operaciones. El número de vueltas hasta llegar a un óptimo local no tiene una cota útil a priori; en la práctica lo limita el presupuesto.

| Parámetro | Valor | Justificación |
|---|---|---|
| Presupuesto | 20.000 evaluaciones | El mismo para todos los métodos (apartado 8.2). |
| Estrategia | primera mejora en $j$, mejor de los $p$ en $i$ | La mejor mejora apenas podría moverse con este presupuesto cuando $p$ es grande. |
| Orden de los candidatos | aleatorio, nuevo en cada vuelta | Diversifica los óptimos locales entre semillas. |
| Tolerancia | $10^{-12}$ | Evita ciclos por errores de redondeo. |
| Solución inicial | azar o voraz | Dos variantes (BL-azar y BL-voraz), comparadas en el apartado 8.2. |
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

#### Diseño experimental

- **Métodos**: búsqueda aleatoria (azar), voraz, BL-azar y BL-voraz (apartado 5.2), recocido simulado (RS) y algoritmo genético (AG) (apartado 5.3).
- **Instancias**: $p = 10$, $20$ y $30$, con los mismos datos.
- **Repeticiones**: 30 por método y valor de $p$, con las semillas 0 a 29. Cada ejecución recibe su propio generador `np.random.default_rng(semilla)`, así que todo es reproducible. La voraz es determinista y sus 30 ejecuciones son idénticas; se mantienen para tratar a todos los métodos igual.
- **Igualdad de condiciones**: todos tienen el mismo presupuesto, como máximo 20.000 evaluaciones de `coste_pmediana`. Los métodos con un criterio de parada propio (la voraz y la búsqueda local) pueden usar menos. También se mide el tiempo de cálculo, pero la comparación se hace por evaluaciones.
- **Referencia**: el gap de una solución $S$ es $100\,(f(S)-f^*)/f^*$, con $f^*$ el óptimo exacto del apartado 8.1. $f^*$ se recalcula con `coste_pmediana` a partir de la solución óptima (`columnas_abiertas`), porque `coste_min` está redondeado a seis decimales. Con $p=30$ ese redondeo es hacia arriba, y una heurística que encontraba exactamente la solución óptima aparecía con un gap ligeramente negativo.
- **Comprobaciones automáticas**: en cada ejecución se verifica que hay $p$ candidatos distintos, que el coste devuelto coincide con `coste_pmediana`, que no baja de $f^*$, que no se supera el presupuesto y que el historial no sube y tiene tantas entradas como evaluaciones. Si alguna falla, el script se detiene. No falló ninguna.
- **Reproducibilidad**: al añadir el AG se volvieron a ejecutar todos los métodos, y las 450 ejecuciones que ya existían dieron exactamente el mismo coste, la misma solución y las mismas evaluaciones. Solo cambia el tiempo.
- **Equipo**: AMD Ryzen 9 7945HX, 32 GB de RAM, Windows 11 y Python 3.12. Las 540 ejecuciones suman 512 s de cálculo.

`scripts/10_experimentos.py` ejecuta los métodos y guarda `results/experimentos.csv` (una fila por ejecución) y `results/convergencia.csv` (el mejor coste cada 100 evaluaciones). `scripts/12_graficas.py` calcula los tests y genera las tablas `results/resumen_metodos.csv` y `results/tests_estadisticos.csv` y las figuras.

#### Calidad de las soluciones

**Tabla 8.2.1.** Gap medio respecto al óptimo (%) y, entre paréntesis, el peor gap de las 30 ejecuciones. En negrita, la mejor media de cada columna.

| Método | $p=10$ | $p=20$ | $p=30$ |
|---|---|---|---|
| Azar | 13,95 (16,68) | 21,45 (24,43) | 23,58 (27,25) |
| Voraz | 1,70 (1,70) | 3,47 (3,47) | 3,82 (3,82) |
| BL-azar | 0,12 (2,06) | 0,34 (1,47) | **0,32** (0,79) |
| BL-voraz | **0,00** (0,00) | **0,29** (0,65) | 0,49 (1,06) |
| RS | 0,13 (0,55) | 0,56 (1,41) | 0,76 (1,62) |
| AG | 0,18 (0,72) | 0,67 (1,37) | 1,05 (1,78) |

**Tabla 8.2.2.** Ejecuciones que alcanzan el óptimo exacto (de 30), evaluaciones medias y tiempo medio por ejecución.

| Método | Óptimo ($p$ = 10 / 20 / 30) | Evaluaciones medias ($p$ = 10 / 20 / 30) | Tiempo medio, s ($p$ = 10 / 20 / 30) |
|---|---|---|---|
| Azar | 0 / 0 / 0 | 20.000 | 0,46 / 0,54 / 0,64 |
| Voraz | 0 / 0 / 0 | 2.895 / 5.690 / 8.385 | 0,03 / 0,07 / 0,12 |
| BL-azar | 28 / 7 / 2 | 6.912 / 16.601 / 19.981 | 0,09 / 0,27 / 0,39 |
| BL-voraz | 30 / 11 / 0 | 8.575 / 19.211 / 19.995 | 0,11 / 0,30 / 0,35 |
| RS | 10 / 0 / 0 | 20.000 | 1,55 / 1,73 / 1,85 |
| AG | 14 / 1 / 0 | 20.000 | 2,58 / 2,87 / 3,13 |

![Gap de cada método en las 30 ejecuciones (sin el azar)](../figures/cajas_gap.png)

- **Todos los métodos superan con mucho al azar.** Ni la mejor de 20.000 soluciones aleatorias baja del 9,7 % de gap con $p=10$: elegir al azar no basta.
- **La voraz** queda entre el 1,7 % y el 3,8 %, y su gap crece con $p$.
- **Las búsquedas locales tienen la mejor media en los tres valores de $p$.** BL-voraz alcanza el óptimo en las 30 ejecuciones con $p=10$, y BL-azar en 28.
- **Media y mediana no siempre ordenan igual.** Con $p=20$, BL-azar tiene mejor mediana que BL-voraz (0,19 % frente a 0,37 %), pero peor media (0,34 % frente a 0,29 %). Por eso los diagramas de cajas muestran todas las ejecuciones y los tests de abajo se basan en rangos, no en medias.
- **Dispersión.** Sin contar la voraz, que es determinista, BL-voraz tiene la menor desviación típica en los tres valores de $p$ (0,00, 0,26 y 0,21 puntos). BL-azar da el peor resultado aislado entre los métodos de mejora (2,06 % con $p=10$), porque depende de la solución de partida.
- **Óptimos locales confirmados.** Con $p=10$, todas las búsquedas locales terminan comprobando que su solución es un óptimo local. Con $p=20$ lo hacen 24 de BL-azar y 7 de BL-voraz, y con $p=30$ ninguna: el presupuesto se agota antes de completar una vuelta sin mejoras (7.920 evaluaciones).
- **Tiempo.** Con el mismo número de evaluaciones, RS y AG tardan entre 1,5 y 3,1 s por ejecución, y las búsquedas locales menos de 0,4 s. RS y AG gastan siempre el presupuesto completo y, además, cada paso suyo tiene un coste extra: generar vecinos al azar, cruzar y comprobar repetidos.

#### Convergencia

![Mejor gap encontrado frente a las evaluaciones](../figures/convergencia.png)

La figura muestra, para cada método, la mediana de las 30 ejecuciones y la banda entre los percentiles 25 y 75 del mejor gap encontrado hasta cada momento. Los dos ejes están en escala logarítmica: el vertical, solo por encima del 0,1 %.

- **BL-azar es la que baja más rápido.** Con $p=10$, su mediana está por debajo del 1 % a las 1.900 evaluaciones y en el óptimo a las 2.800. Con $p=30$ baja del 1 % a las 7.200 evaluaciones, antes que cualquier otro método.
- **La voraz** empieza muy arriba, con gaps superiores al 100 %, porque sus primeras evaluaciones son soluciones incompletas. Su curva queda plana cuando termina. BL-voraz sigue su misma curva hasta ese momento y a partir de ahí mejora.
- **El AG es el que mejor empieza, pero se estanca.** Con 1.000 evaluaciones tiene la menor mediana con $p=20$ y $p=30$ (9,4 % y 10,6 %, frente a 14,4 % y 20,9 % de BL-azar), pero después mejora despacio y termina por detrás de RS en mediana (la diferencia solo es significativa con $p=30$; ver los tests).
- **El RS avanza despacio hasta el último tercio del presupuesto.** Con $p=10$, su mediana sigue en el 12,3 % a las 5.000 evaluaciones y no baja del 1 % hasta las 14.000. Es lo esperable: mientras la temperatura es alta acepta muchos empeoramientos. Su curva sigue bajando en la evaluación 20.000, lo que indica que con más presupuesto todavía mejoraría.
- **El azar** apenas mejora tras las primeras evaluaciones: pasa del 18,9 % al 14,0 % de mediana entre las 1.000 y las 20.000 evaluaciones con $p=10$.

#### Tests estadísticos

Las 30 ejecuciones de cada método son **muestras independientes**: cada $p$ es una única instancia, y la semilla $k$ de un método no tiene ninguna relación con la semilla $k$ de otro. Por eso no se usan el test de rangos con signo de Wilcoxon ni el de Friedman, que necesitan datos emparejados por bloques. Tampoco se puede suponer normalidad (hay muchos ceros exactos, la voraz es constante y las distribuciones son asimétricas), así que se usan tests no paramétricos. Para cada $p$, por separado:

1. **Kruskal-Wallis** (Kruskal y Wallis, 1952) comprueba si algún método se distribuye de forma distinta a los demás.
2. **Test de suma de rangos de Wilcoxon**, equivalente al test U de Mann-Whitney (Wilcoxon, 1945; Mann y Whitney, 1947), bilateral, para cada una de las 15 parejas de métodos.
3. **Corrección de Holm** (Holm, 1979) sobre esas 15 comparaciones. Haciendo 15 tests al 5 % sin corregir, la probabilidad de obtener algún falso positivo sería muy alta.
4. **Tamaño del efecto $\hat A_{12}$** de Vargha y Delaney (2000), adaptado a minimización: la probabilidad de que una ejecución del método A dé menor coste que una del método B, contando los empates como medio. $\hat A_{12} = 0{,}5$ significa que no hay diferencia; Vargha y Delaney consideran el efecto pequeño a partir de 0,56, mediano a partir de 0,64 y grande a partir de 0,71 (y simétricamente por debajo de 0,5). Completa al p-valor, que con 30 ejecuciones puede salir significativo para diferencias muy pequeñas. Arcuri y Briand (2011) recomiendan esta combinación de test U y $\hat A_{12}$ para comparar algoritmos aleatorizados.

Se usa $\alpha = 0{,}05$. Kruskal-Wallis rechaza que todos los métodos sean iguales en los tres casos ($H$ = 149, 135 y 149; $p < 10^{-26}$). Por parejas:

- Todos los métodos son significativamente mejores que el azar, y BL-azar, BL-voraz, RS y AG lo son también frente a la voraz, en los tres valores de $p$ (p-valor corregido $\le 2{,}9\cdot10^{-10}$; $\hat A_{12} \ge 0{,}97$ en todas estas comparaciones).
- La tabla 8.2.3 recoge las comparaciones entre los métodos de mejora.

**Tabla 8.2.3.** $\hat A_{12}$ (probabilidad de que el primer método dé menor coste que el segundo) y, entre paréntesis, p-valor con corrección de Holm. n.s.: diferencia no significativa.

| Comparación | $p=10$ | $p=20$ | $p=30$ |
|---|---|---|---|
| BL-azar frente a RS | 0,78 ($7{,}8\cdot10^{-5}$) | 0,69 (0,034) | 0,84 ($2{,}7\cdot10^{-5}$) |
| BL-azar frente a AG | 0,72 (0,0013) | 0,75 (0,0042) | 0,95 ($9{,}2\cdot10^{-9}$) |
| BL-voraz frente a RS | 0,83 ($7{,}8\cdot10^{-7}$) | 0,71 (0,025) | 0,73 (0,0058) |
| BL-voraz frente a AG | 0,77 ($2{,}7\cdot10^{-5}$) | 0,80 ($3{,}2\cdot10^{-4}$) | 0,91 ($2{,}5\cdot10^{-7}$) |
| BL-azar frente a BL-voraz | 0,47 (0,32; n.s.) | 0,48 (0,82; n.s.) | 0,70 (0,015) |
| RS frente a AG | 0,51 (0,85; n.s.) | 0,59 (0,42; n.s.) | 0,70 (0,015) |

Conclusiones de los tests:

- **Las dos búsquedas locales son significativamente mejores que RS y que AG en los tres valores de $p$**, con efectos de medianos a grandes ($\hat A_{12}$ entre 0,69 y 0,95; grandes en 10 de las 12 comparaciones; las dos medianas son las de RS con $p=20$, 0,691 y 0,705 sin redondear).
- **La solución de partida solo importa con $p=30$**, y entonces es mejor empezar al azar: la voraz consume 8.385 evaluaciones y deja menos presupuesto a la búsqueda. Con $p=10$ y $p=20$, la diferencia entre BL-azar y BL-voraz no es significativa, aunque sus medias sean distintas.
- **RS y AG solo se distinguen con $p=30$**, a favor de RS.
- **Las diferencias son significativas, pero pequeñas en términos absolutos.** La mayor entre métodos de mejora, BL-azar frente a AG con $p=30$, es de 0,73 puntos de gap: unos 1,6 segundos de viaje medio por habitante. Además, estos resultados valen para este presupuesto y estos parámetros. El apartado 9 discute por qué.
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

### Adrián Rodríguez Pérez

**Herramienta.** Claude Code (aplicación de escritorio para Windows, modelo Claude Opus 5.5, de Anthropic), con acceso a la carpeta del repositorio en mi ordenador. Podía leer y escribir ficheros, ejecutar Python, git y la herramienta de línea de órdenes de GitHub, y consultar Crossref y la web para verificar referencias. La usé en una misma conversación entre el 20 de noviembre y el 3 de diciembre.

**Para qué la usé.**

- **Preparar el entorno**: clonar el repositorio, crear el entorno virtual y comprobar que `scripts/07_soluciones_aleatorias.py` reproducía exactamente las cifras de Pablo.
- **Entender antes de programar**: le pedí que me explicara `src/modelo.py` y los datos. Antes de cada método me proponía un diseño con sus decisiones (primera o mejor mejora, solución inicial, qué hacer si no alcanza el presupuesto, cómo contar el historial) y no programaba nada hasta que yo lo aprobaba.
- **Implementación**: escribió `busqueda_aleatoria`, `voraz` y `busqueda_local` en `src/heuristicas.py` y los scripts `10_experimentos.py` y `12_graficas.py`. Cada método se probó con scripts de comprobación aparte: presupuesto, historial, reproducibilidad con semillas y que ningún coste bajara del óptimo.
- **Estadística**: propuso los tests no emparejados (Kruskal-Wallis, Mann-Whitney, Holm y $\hat A_{12}$) y me explicó por qué no encajaban el Wilcoxon emparejado ni Friedman.
- **Gráficas**: generó las figuras, las revisó mirando las imágenes y corrigió lo que fallaba.
- **Memoria**: redactó un primer borrador de los apartados 5.2 y 8.2 y de esta declaración, con todas las cifras sacadas de `results/`, y verificó las referencias nuevas en Crossref (Holm, 1979, que no tiene DOI, en otra fuente). Después revisamos el texto juntos, apartado por apartado.
- **Revisión cruzada**: contrastó con `results/` las cifras de la discusión de Joel (apartado 9) y me preparó la lista de lo que no cuadraba para pasársela.
- **Git**: los commits y los pull requests de mis ramas.

**Ejemplos de peticiones.**

- «Necesito que ENTIENDA todo lo que hagamos [...] explícame cada paso, ve poco a poco y no hagas nada que no sepa explicar», al empezar.
- «Empieza por: (1) ayudarme a clonar el repositorio y crear el entorno, (2) explicarme src/modelo.py y los datos, (3) proponerme cómo implementar la voraz, paso a paso».
- «Sí, impleméntala así», después de leer su propuesta de diseño para la búsqueda local (primera mejora, solución inicial al azar o voraz).
- Al final, le pedí revisar conmigo, apartado por apartado, el borrador de mis apartados de la memoria antes de entregarlo.

**Errores detectados.**

- **Un falso error que destapó un problema real.** Con $p=30$ saltó la comprobación de que ningún coste puede bajar del óptimo. Al investigarlo vimos que la búsqueda local había encontrado exactamente la solución de Pablo, y que el problema era que `coste_min` está redondeado a seis decimales hacia arriba (3,6273908 → 3,627391). Desde entonces el óptimo se recalcula a partir de la solución (apartado 8.2).
- **El test previsto no era el adecuado.** El plan del grupo hablaba de Wilcoxon o Friedman, pero cada $p$ es una única instancia y las ejecuciones de métodos distintos no están emparejadas. Se usó la versión de suma de rangos, con corrección de Holm.
- **Figuras**: en la primera versión de la convergencia, la leyenda tapaba el título, la línea de la voraz quedaba oculta bajo la de BL-voraz (son idénticas hasta que termina la voraz) y el subtítulo se cortaba. Lo vimos al revisar las imágenes y se corrigió.
- **Borrador de la memoria**: al revisarlo encontramos dos errores suyos. Afirmaba que en la voraz «con costes reales no hay empates», algo que no estaba demostrado (solo lo habíamos observado con nuestros datos). Y contaba 9 efectos grandes de 12 en los tests, cuando con los valores sin redondear son 10. Ambos se corrigieron.
- **Cifras de otros documentos**: el número de soluciones con $p=10$ es $\binom{294}{10} \approx 1{,}1\cdot10^{18}$ y no $10^{17}$, como aparecía en mi propio enunciado inicial. Tampoco era cierto que la búsqueda local llegara al óptimo «casi siempre»: solo pasa con $p=10$.

**Valoración.** Me ha permitido avanzar rápido sin dejar de entender lo que hacía, porque la IA proponía el diseño y explicaba cada decisión antes de programar. Lo más útil fueron las comprobaciones automáticas: el problema del redondeo apareció porque el código verificaba que ningún resultado bajara del óptimo. Aun así, hay que revisar todo lo que produce: sus primeras figuras tenían fallos y los números siempre hay que contrastarlos con `results/`. He revisado el código y el texto para poder explicar cada decisión.

## 12. Referencias

- Arcuri, A. y Briand, L. (2011). A practical guide for using statistical tests to assess randomized algorithms in software engineering. En *Proceedings of the 33rd International Conference on Software Engineering (ICSE '11)*, 1–10. https://doi.org/10.1145/1985793.1985795
- Boeing, G. (2017). OSMnx: New methods for acquiring, constructing, analyzing, and visualizing complex street networks. *Computers, Environment and Urban Systems*, 65, 126–139.
- Church, R. y ReVelle, C. (1974). The maximal covering location problem. *Papers of the Regional Science Association*, 32(1), 101–118.
- Dijkstra, E. W. (1959). A note on two problems in connexion with graphs. *Numerische Mathematik*, 1, 269–271.
- Haimes, Y. Y., Lasdon, L. S. y Wismer, D. A. (1971). On a bicriterion formulation of the problems of integrated system identification and system optimization. *IEEE Transactions on Systems, Man, and Cybernetics*, SMC-1(3), 296–297.
- Hakimi, S. L. (1964). Optimum locations of switching centers and the absolute centers and medians of a graph. *Operations Research*, 12(3), 450–459.
- Holm, S. (1979). A simple sequentially rejective multiple test procedure. *Scandinavian Journal of Statistics*, 6(2), 65–70. https://www.jstor.org/stable/4615733
- Instituto Nacional de Estadística. *Censo de Población y Viviendas 2021: indicadores por sección censal* y *cartografía de secciones censales 2021*. https://www.ine.es/censos2021/ (consultado el 10 de octubre de 2026).
- Kariv, O. y Hakimi, S. L. (1979). An algorithmic approach to network location problems. II: The p-medians. *SIAM Journal on Applied Mathematics*, 37(3), 539–560.
- Kruskal, W. H. y Wallis, W. A. (1952). Use of ranks in one-criterion variance analysis. *Journal of the American Statistical Association*, 47(260), 583–621. https://doi.org/10.1080/01621459.1952.10483441
- Kuehn, A. A. y Hamburger, M. J. (1963). A heuristic program for locating warehouses. *Management Science*, 9(4), 643–666. https://doi.org/10.1287/mnsc.9.4.643
- Mann, H. B. y Whitney, D. R. (1947). On a test of whether one of two random variables is stochastically larger than the other. *The Annals of Mathematical Statistics*, 18(1), 50–60. https://doi.org/10.1214/aoms/1177730491
- OpenStreetMap contributors (2026). *OpenStreetMap*. Datos con licencia ODbL. https://www.openstreetmap.org
- Vargha, A. y Delaney, H. D. (2000). A critique and improvement of the CL common language effect size statistics of McGraw and Wong. *Journal of Educational and Behavioral Statistics*, 25(2), 101–132. https://doi.org/10.3102/10769986025002101
- Whitaker, R. A. (1983). A fast algorithm for the greedy interchange for large-scale clustering and median location problems. *INFOR: Information Systems and Operational Research*, 21(2), 95–108. https://doi.org/10.1080/03155986.1983.11731889
- Wilcoxon, F. (1945). Individual comparisons by ranking methods. *Biometrics Bulletin*, 1(6), 80–83. https://doi.org/10.2307/3001968
