# Localización óptima de puntos de recarga de vehículos eléctricos en Gran Canaria

**Autores:** Pablo Castillo Garcerá, Adrián Rodríguez Pérez, Joel López Guillén
**Asignatura:** Optimización y Heurística · Grado en Ciencia e Ingeniería de Datos · ULPGC · Curso 2026-27

## 1. Resumen

Este trabajo estudia dónde instalar *p* puntos de recarga de vehículos eléctricos en Gran Canaria. Con datos abiertos (la población de las 582 secciones censales del Censo 2021, 294 ubicaciones candidatas de OpenStreetMap y una matriz de tiempos en coche calculada sobre la red de carreteras) se formulan dos modelos de localización: la p-mediana, que minimiza el tiempo medio de viaje hasta el cargador más cercano, y la cobertura máxima, que maximiza la población con un cargador a 10 minutos o menos.

Ambos se resuelven de forma exacta con programación lineal entera (PuLP y HiGHS) para *p* = 10, 20 y 30. Los óptimos sirven de referencia para comparar cinco métodos aproximados propios: búsqueda aleatoria, heurística voraz, búsqueda local de Teitz y Bart, recocido simulado y algoritmo genético, con el mismo presupuesto de evaluaciones, 30 semillas y tests no paramétricos. La búsqueda local es la mejor: queda a menos de un 0,5 % del óptimo de media, desde la solución voraz lo alcanza en las 30 ejecuciones con *p* = 10 (en 28 desde soluciones al azar), tarda menos de medio segundo y supera de forma significativa al recocido y al genético.

Una extensión con la ε-restricción obtiene el frente de Pareto entre eficiencia y cobertura, y muestra que maximizar la cobertura puede abandonar a las zonas aisladas; según el análisis de sensibilidad, con umbrales de 15 o 20 minutos y 20 cargadores o más la cobertura se satura. Por último, la comparación con los 48 cargadores registrados en OpenStreetMap indica que, bien colocados, el tiempo medio bajaría un 43 %, con la salvedad de que esa fuente está incompleta en el sur de la isla.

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

**Complejidad.** Kariv y Hakimi (1979) demostraron que la p-mediana en un grafo general es NP-difícil. Para nuestro tamaño (294 candidatos), con *p* = 10 hay C(294, 10) ≈ 1,1·10¹⁸ soluciones posibles, de modo que la enumeración es inviable. La programación entera sí resuelve nuestras instancias de forma exacta (apartado 8.1), pero el tiempo crece rápidamente con el tamaño, y eso justifica estudiar heurísticas.

**Métodos heurísticos.** La heurística de intercambio de vértices de Teitz y Bart (1968) —cerrar una instalación abierta y abrir una cerrada mientras mejore el coste— sigue siendo la referencia de búsqueda local para la p-mediana. Su limitación es que se detiene en el primer óptimo local. Las metaheurísticas tratan de escapar de esos óptimos locales; la revisión de Mladenović, Brimberg, Hansen y Moreno-Pérez (2007) repasa los avances en la resolución de la p-mediana con este tipo de métodos. En este trabajo usamos dos:

- El **recocido simulado** (Kirkpatrick, Gelatt y Vecchi, 1983) acepta empeoramientos con una probabilidad que decrece con una «temperatura». Murray y Church (1996) lo aplicaron a la p-mediana y a la cobertura máxima y lo compararon con una heurística de intercambio.
- Los **algoritmos genéticos** (Holland, 1975) hacen evolucionar una población de soluciones mediante selección, cruce y mutación. Alp, Erkut y Drezner (2003) propusieron uno específico para la p-mediana cuyo cruce parte de la unión de las instalaciones de los dos padres y se apoya en una heurística voraz; según sus autores, obtiene buenas soluciones en poco tiempo.

**Aplicación a puntos de recarga.** Los modelos de localización se han usado para planificar redes de recarga de vehículos eléctricos. Por ejemplo, Frade, Ribeiro, Gonçalves y Antunes (2011) aplicaron un modelo de cobertura máxima para situar cargadores en un barrio de Lisboa. Hay dos formas principales de representar la demanda:

- **Demanda en nodos**, como en este trabajo: la demanda se sitúa en puntos (donde vive o trabaja la gente) y se aplican la p-mediana o la cobertura.
- **Demanda en flujos**: Kuby y Lim (2005) propusieron el modelo de localización para recargar flujos (*flow-refueling location model*), que coloca *p* estaciones para maximizar el volumen de trayectos que pueden completarse recargando por el camino. Su motivación es que, en los modelos de captura de flujos anteriores, un trayecto cuenta como servido si pasa por una sola estación, y eso no basta para vehículos con autonomía limitada.

Las revisiones recientes recogen la variedad de modelos y métodos de resolución del problema de localización de estaciones de recarga (Kchaou-Boujelben, 2021) y clasifican los enfoques de planificación en los basados en nodos, en rutas y en recorridos o actividades (Metais et al., 2022). Nuestro trabajo usa el enfoque basado en nodos, a escala insular, sobre la red de carreteras real de Gran Canaria y la población del Censo 2021. El enfoque basado en flujos queda como trabajo futuro (apartado 10).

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

Para estudiar el conflicto entre los dos objetivos se usa el método de la ε-restricción (Haimes, Lasdon y Wismer, 1971): se minimiza el tiempo medio (4.2) añadiendo como restricción que la población cubierta a $T$ minutos sea al menos una fracción $\varepsilon$:

$$
\sum_{i \in I} w_i\, z_i \;\ge\; \varepsilon\, W, \qquad z_i \le \sum_{j \in N_i} y_j \;\; \forall i \in I .
$$

Resolviéndolo para varios valores de $\varepsilon$, entre la cobertura que alcanza la p-mediana y la máxima posible, se obtienen soluciones **débilmente** óptimas de Pareto: no existe otra solución que mejore **a la vez** los dos objetivos. Para que lo fueran en sentido estricto haría falta una segunda etapa (maximizar la cobertura con el tiempo medio fijado), que no se ha hecho. La excepción es el extremo derecho: con $\varepsilon$ igual a la cobertura máxima exacta, ninguna solución cubre más, y entre las que cubren eso mismo se elige la de menor tiempo medio, así que es óptima de Pareto en sentido estricto.

### 4.5 Tipo de problema

- **Discreto**: las decisiones son binarias ($y_j$). Es un problema de **programación lineal entera** (mixta, porque $x_{ij}$ y $z_i$ son continuas).
- **Lineal**: el objetivo y las restricciones son lineales en las variables. La función $f(S)$ de los métodos aproximados no es lineal en $S$, pero el modelo entero equivalente sí lo es.
- **No convexo**: el conjunto factible, formado por los vectores binarios $y$ con $p$ unos, no es convexo (el punto medio de dos soluciones no es una solución). Su **relajación lineal**, con $0 \le y_j \le 1$, sí es un problema lineal y por tanto convexo. Es la que resuelve en cada nodo la ramificación (apartado 5.1), y en este problema es muy ajustada (apartado 8.1).
- **Con restricciones** y **determinista**: población y tiempos se tratan como datos conocidos.
- **NP-difícil**: la p-mediana en un grafo general es NP-difícil (Kariv y Hakimi, 1979). El número de soluciones posibles es $\binom{294}{p}$: unas $1{,}1\cdot 10^{18}$ para $p=10$, $4{,}9 \cdot 10^{30}$ para $p=20$ y $9{,}2 \cdot 10^{40}$ para $p=30$. Recorrerlas todas no es viable.
- **Tamaño del modelo entero** de la p-mediana: 294 variables binarias, $582 \times 294 = 171.108$ variables continuas $x_{ij}$ y $582 + 171.108 + 1 = 171.691$ restricciones. La cobertura máxima es mucho más pequeña: 294 binarias y hasta 582 continuas.

## 5. Métodos
### 5.1 Métodos exactos: programación lineal entera

Los modelos del apartado 4 se escriben con **PuLP** (Mitchell et al., 2011), una librería de Python para modelar problemas lineales, y se resuelven con **HiGHS** (Huangfu y Hall, 2018), un resolutor de código abierto. HiGHS resuelve los problemas enteros por **ramificación y corte** (*branch and cut*), una variante de la ramificación y acotación: resuelve la relajación lineal (las $y_j$ pueden tomar valores entre 0 y 1), añade planos de corte que la ajustan, ramifica sobre las variables que salen fraccionarias y descarta las ramas cuya cota no puede mejorar la mejor solución entera encontrada. Cuando la cota y la mejor solución coinciden, el resultado es un **óptimo demostrado**, no solo una buena solución.

Hay tres funciones en `src/exacto.py`:

- `pmediana_exacta(w, t, p)`: el modelo 4.2.
- `cobertura_exacta(w, t, p, umbral_min)`: el modelo 4.3.
- `pmediana_exacta(..., cobertura_min=ε)`: el modelo 4.2 con la restricción de cobertura de 4.4 (ε-restricción).

Decisiones de diseño:

- **$x_{ij}$ y $z_i$ continuas.** Como se explicó en el apartado 4, con $y$ binaria la solución óptima es entera de todos modos. Declararlas continuas no cambia el óptimo y reduce mucho el trabajo de la ramificación: solo hay 294 variables enteras.
- **Secciones no cubribles.** En la cobertura máxima, las secciones sin ningún candidato a 10 minutos o menos no se incluyen en el modelo, porque no pueden contribuir al objetivo.
- **Límite de tiempo** de 900 s por problema. Si se alcanzara, HiGHS devolvería la mejor solución encontrada y la diferencia con la cota (gap). En todos los casos de este trabajo el resolutor terminó antes con un óptimo demostrado (estado `Optimal`).
- **Coste recalculado.** El coste de la solución devuelta se vuelve a calcular con `coste_pmediana` (apartado 6), la misma función que usan los métodos aproximados. Así las comparaciones del apartado 8 no dependen del redondeo interno del resolutor.

**Complejidad.** La ramificación y acotación tiene, en el peor caso, coste exponencial en el número de variables enteras: el problema es NP-difícil (apartado 4.5). En la práctica, la relajación lineal de la p-mediana es muy ajustada. Lo hemos comprobado con nuestros datos (apartado 8.1, Tabla 8.1.2): con $p = 10$ y $p = 30$ la relajación ya da una solución entera, y con $p = 20$ queda a un 0,05 % del óptimo, con solo 6 de las 294 $y_j$ fraccionarias. Por eso el resolutor la cierra en minutos. Lo que más tiempo consume aquí es el tamaño del modelo, con 171.108 variables $x_{ij}$, más que la ramificación: resolver solo la relajación lineal lleva casi lo mismo que el problema entero, medidos en las mismas condiciones. La cobertura máxima, con menos de 900 variables, se resuelve en menos de un segundo.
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

Se empieza sin cargadores y se abren de uno en uno, eligiendo siempre el que más reduce el coste.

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
- **Sin evaluación incremental.** Un intercambio se podría evaluar más rápido actualizando solo las distancias de las secciones afectadas, en lugar de recalcular el coste completo. No se ha hecho porque exige calcular el coste fuera de `coste_pmediana`, y entonces una evaluación de la búsqueda local no costaría lo mismo que una de los demás métodos.

**Complejidad.** Una vuelta completa cuesta $p(|J|-p)$ evaluaciones, es decir, $O(p^2\cdot|J|\cdot|I|)$ operaciones. El número de vueltas hasta llegar a un óptimo local no tiene una cota útil a priori; en la práctica lo limita el presupuesto.

| Parámetro | Valor | Justificación |
|---|---|---|
| Presupuesto | 20.000 evaluaciones | El mismo para todos los métodos (apartado 8.2). |
| Estrategia | primera mejora en $j$, mejor de los $p$ en $i$ | La mejor mejora apenas podría moverse con este presupuesto cuando $p$ es grande. |
| Orden de los candidatos | aleatorio, nuevo en cada vuelta | Diversifica los óptimos locales entre semillas. |
| Tolerancia | $10^{-12}$ | Evita ciclos por errores de redondeo. |
| Solución inicial | azar o voraz | Dos variantes (BL-azar y BL-voraz), comparadas en el apartado 8.2. |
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

La elección de *T_f* fue una decisión de diseño importante. En una primera versión, *T_f* se calibraba con la media Δ̄, igual que *T₀*. Pero la media la inflan unos pocos intercambios muy malos (cerrar un cargador que da servicio a mucha población). En pruebas durante el desarrollo (con una versión intermedia del código; estas cifras no se pueden reproducir con la versión final), con ese *T_f* un empeoramiento pequeño todavía se aceptaba casi la mitad de las veces al final de la ejecución, y el gap medio era del 4–6 %. Calibrar *T_f* con Δmin lo bajó por debajo del 1 %. En los experimentos, cada ejecución tarda de media entre 1,5 y 1,8 s (apartado 8.2).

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

**Evitar los repetidos.** La primera versión no tenía este paso. En pruebas durante el desarrollo (con una versión intermedia, no reproducibles con el código final), alrededor del 80 % de las evaluaciones correspondían a soluciones ya evaluadas: la población convergía prematuramente, los padres eran casi iguales y el cruce devolvía uno de ellos. Mutar los hijos repetidos hasta que sean nuevos redujo el gap medio con *p* = 20 de un 2,6 % a un 0,5 % (10 semillas).

## 6. Implementación

Todo el código está en Python y se encuentra en el repositorio del proyecto. Las versiones exactas de las librerías están en `requirements.txt`: pandas, GeoPandas, OSMnx, SciPy, PuLP, highspy, Matplotlib y pytest.

### 6.1 Organización

```
scripts/   01–06  datos: población, mapa, cargadores, candidatos, red de carreteras, matriz de tiempos
           07     línea base aleatoria inicial
           08–09  óptimos exactos: p-mediana y cobertura máxima
           10, 12 experimentos con todos los métodos, gráficas y tests estadísticos
           11     extensión eficiencia-equidad (frente de Pareto)
           13     comparación con la red de cargadores actual
           14     genera el PDF de esta memoria
           15     relajación lineal de la p-mediana (apartado 8.1)
           16     sensibilidad al umbral de cobertura (apartado 8.3)
src/       modelo.py         datos, función objetivo e indicadores (común a todos)
           exacto.py         programación lineal entera (apartado 5.1)
           heuristicas.py    azar, voraz y búsqueda local (apartado 5.2)
           metaheuristicas.py  recocido simulado y algoritmo genético (apartado 5.3)
           red.py            tiempos por la red de carreteras
tests/     pruebas automáticas de las metaheurísticas (pytest)
data/      raw/ (descargas, se regeneran) y processed/ (datos listos para usar)
results/   resultados en CSV;  figures/  figuras;  memoria/  este documento
```

Los scripts se ejecutan en orden numérico y cada uno lee lo que han dejado los anteriores. Las descargas se guardan en `data/raw/` la primera vez y no se repiten, así que el proyecto se puede reproducir aunque las fuentes cambien o estén caídas.

### 6.2 Forma común de los métodos

Para comparar métodos escritos por personas distintas, todos siguen la misma interfaz:

```python
def metodo(w, t, p, rng, max_evals=20_000) -> dict(abiertos, coste, evals, historial)
```

- `w` y `t` son la población y la matriz de tiempos. `p` es el número de cargadores.
- `rng` es un generador de números aleatorios de NumPy con la semilla ya fijada. Toda la aleatoriedad del método sale de él, así que con la misma semilla se obtiene siempre el mismo resultado.
- Cada llamada a `coste_pmediana` cuenta como una evaluación, y ningún método puede superar `max_evals`.
- `historial` guarda el mejor coste encontrado tras cada evaluación, y con él se dibujan las curvas de convergencia.

La función objetivo, `coste_pmediana` en `src/modelo.py`, es la misma para todos y no se reimplementa en ningún método. Así, una evaluación cuesta lo mismo en todos ellos y la comparación por número de evaluaciones es justa.

### 6.3 Trabajo en grupo y control de calidad

- **Ramas y revisión.** Pablo mantenía la rama principal. Adrián y Joel trabajaron cada uno en su propia rama y abrieron un *pull request* por cada parte. Antes de unirlo, Pablo, con ayuda de la IA, lo revisó y lo ejecutó por separado, comprobando que las soluciones eran válidas, que se respetaba el presupuesto, que el resultado era reproducible con la misma semilla y que ningún coste bajaba del óptimo exacto.
- **Pruebas automáticas.** Las metaheurísticas tienen 17 pruebas con pytest (`tests/`), y el script de experimentos verifica cada ejecución al momento (apartado 8.2).
- **Historial.** El repositorio conserva el historial completo de cambios, con commits desde el 7 de octubre hasta el final del proyecto.

### 6.4 Dificultades encontradas

- **Servicio de OpenStreetMap saturado.** La Overpass API rechazaba las peticiones sin un identificador propio (error 406) y se saturaba a menudo (errores 429, 502 y 504). Se añadió un identificador del proyecto, reintentos con pausas y la caché local de las descargas.
- **Cambios en PuLP 4.** La versión 4 de PuLP no incluye ningún resolutor y cambió la forma de crear variables y de leer el resultado. Se instaló HiGHS (`highspy`) y se adaptó el código a la nueva interfaz.
- **Datos del INE.** El servicio de cartografía devuelve juntos los polígonos de distrito y de sección. Sin filtrar los primeros, la población se duplicaba.
- **Redondeo del óptimo.** Guardar el óptimo con seis decimales hizo que una heurística que encontraba exactamente la solución óptima apareciera con un gap negativo. Desde entonces el óptimo se recalcula a partir de la solución (apartado 8.2).
- **Tamaño del modelo exacto.** Las 171.108 variables de la p-mediana hacen que construir y resolver cada caso lleve entre 5 y 7 minutos. El frente de Pareto (5 puntos) y el caso $p = 48$ se calcularon en segundo plano.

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

Resultado: **582 secciones, los 21 municipios de la isla y 856.137 habitantes**, que coincide con la población total que da el Censo 2021 del INE para la isla. La mediana es de unas 1.400 personas por sección. La sección menos poblada tiene un solo habitante: está en la zona industrial de Arinaga (Agüimes), y el dato es correcto.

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

`scripts/08_pmediana_exacta.py` y `scripts/09_cobertura_exacta.py` resuelven los dos modelos para $p = 10$, 20 y 30 (resultados en `data/processed/optimo_pmediana.csv` y `optimo_cobertura.csv`). Todos los casos terminaron con un óptimo demostrado. Los tiempos son de un AMD Ryzen 9 5900X con 32 GB de RAM, Windows 11 y Python 3.14, e incluyen construir el modelo. Los experimentos del apartado 8.2 se hicieron en otro equipo (apartado 8.2), así que los tiempos de los dos apartados solo son comparables en orden de magnitud.

**Tabla 8.1.1.** Óptimos exactos. La cobertura es la población con un cargador a 10 minutos o menos.

| $p$ | p-mediana: tiempo medio | p-mediana: cobertura | tiempo de cálculo | Cobertura máxima: cobertura | Cobertura máxima: tiempo medio | tiempo de cálculo |
|---|---|---|---|---|---|---|
| 10 | **5,71 min** | 88,0 % | 288 s | **90,6 %** | 6,37 min | 0,7 s |
| 20 | **4,27 min** | 93,5 % | 383 s | **96,4 %** | 5,34 min | 0,8 s |
| 30 | **3,63 min** | 94,3 % | 402 s | **97,7 %** | 4,96 min | 0,9 s |

Para situar estas cifras:

- **Cota inferior.** Con los 294 candidatos abiertos, el tiempo medio sería de 2,17 min y la cobertura del 97,7 %, que es el máximo alcanzable con estos candidatos: hay secciones sin ningún candidato a 10 minutos o menos. Con $p = 30$, la cobertura máxima ya alcanza ese techo.
- **Línea base.** La mejor de 1.000 soluciones al azar (`scripts/07`) da 6,72, 5,34 y 4,71 min para $p = 10$, 20 y 30. El óptimo mejora a la mejor solución aleatoria entre un 15 y un 23 %.
- **Rendimientos decrecientes.** Pasar de 10 a 20 cargadores ahorra 1,44 min de tiempo medio; pasar de 20 a 30, solo 0,64.
- **Dificultad muy distinta.** La cobertura máxima se resuelve en menos de un segundo, frente a los 5–7 minutos de la p-mediana, porque su modelo es unas 200 veces más pequeño (apartado 4.5).

**Relajación lineal.** Para ver cuánto trabajo de ramificación hace falta, `scripts/15_relajacion_lineal.py` resuelve la p-mediana con $0 \le y_j \le 1$ en lugar de $y_j \in \{0,1\}$ (`results/relajacion_lineal.csv`). El valor de la relajación es una cota inferior del óptimo entero.

**Tabla 8.1.2.** Relajación lineal de la p-mediana frente al óptimo entero.

| $p$ | Relajación lineal | Óptimo entero | Diferencia | $y_j$ fraccionarias | Tiempo: relajación | Tiempo: entero |
|---|---|---|---|---|---|---|
| 10 | 5,7125 min | 5,7125 min | 0 % | 0 | 465 s | 454 s |
| 20 | 4,2687 min | 4,2706 min | 0,045 % | 6 | 430 s | 454 s |
| 30 | 3,6274 min | 3,6274 min | 0 % | 0 | 419 s | 412 s |

Con $p = 10$ y $p = 30$ la relajación ya es entera: el resolutor no necesita ramificar. Con $p = 20$ la diferencia es mínima. Los dos tiempos de cada fila se midieron en la misma ejecución, uno detrás de otro y sin otros cálculos en marcha, y son casi iguales: casi todo el tiempo de la p-mediana se va en resolver un programa lineal tan grande, no en la ramificación. (En esta ejecución el equipo tardó más que en la de la Tabla 8.1.1; lo que se compara aquí son los dos tiempos de una misma fila.) Es coherente con el planteamiento de ReVelle y Swain (1970), que propusieron resolver esta formulación como un programa lineal y ramificar solo cuando la solución no saliera entera.

![p-mediana óptima con p = 10](../figures/pmediana_p10.png)

**Dónde se colocan los cargadores ($p = 10$).** La p-mediana pone dos cargadores en Las Palmas de Gran Canaria, uno en cada uno de estos municipios: Arucas, Gáldar, Santa Brígida, Telde, Ingenio, Santa Lucía de Tirajana (Vecindario) y San Bartolomé de Tirajana (Maspalomas), y **uno en La Aldea de San Nicolás**, en el oeste. La Aldea tiene unos 7.500 habitantes y, sin ese cargador, quedaría a más de 40 minutos de cualquier otro: aunque sea poca población, pesa mucho en el tiempo total. Las secciones de la cumbre quedan a 30–35 minutos.

![Cobertura máxima con p = 10](../figures/cobertura_p10.png)

La cobertura máxima, en cambio, **quita el cargador de La Aldea** y reparte los diez entre la capital (dos), el norte y el interior norte (Gáldar, Firgas, Teror y Santa Brígida), Telde, el sureste (Ingenio y Agüimes) y Maspalomas. Para ella, cubrir a las 7.500 personas de La Aldea vale menos que cubrir a más gente en otras zonas, y que La Aldea quede a 11 minutos o a 57 le da igual, porque en los dos casos "no cuenta". El apartado 8.3 estudia este conflicto.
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
| RS | 10 / 0 / 0 | 20.000 | 1,55 / 1,73 / 1,84 |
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

- **BL-azar es la que antes baja del 1 %.** Con $p=10$, su mediana está por debajo del 1 % a las 1.900 evaluaciones y en el óptimo a las 2.800. Con $p=30$ baja del 1 % a las 7.200 evaluaciones, antes que cualquier otro método.
- **La voraz** empieza muy arriba, con gaps superiores al 100 %, porque sus primeras evaluaciones son soluciones incompletas. Su curva queda plana cuando termina. BL-voraz sigue su misma curva hasta ese momento y a partir de ahí mejora.
- **El AG es el que mejor empieza, pero se estanca.** Con 1.000 evaluaciones tiene la menor mediana con $p=20$ y $p=30$ (9,4 % y 10,6 %, frente a 14,4 % y 20,9 % de BL-azar), pero después mejora despacio y termina por detrás de RS en mediana (la diferencia solo es significativa con $p=30$; ver los tests).
- **El RS avanza despacio hasta el último tercio del presupuesto.** Con $p=10$, su mediana sigue en el 12,3 % a las 5.000 evaluaciones y no baja del 1 % hasta las 14.000. Es lo esperable: mientras la temperatura es alta acepta muchos empeoramientos. Su curva sigue bajando en la evaluación 20.000, lo que indica que con más presupuesto todavía mejoraría.
- **El azar** apenas mejora tras las primeras evaluaciones: pasa del 18,9 % al 14,0 % de mediana entre las 1.000 y las 20.000 evaluaciones con $p=10$.

#### Tests estadísticos

Las 30 ejecuciones de cada método son **muestras independientes**: cada $p$ es una única instancia, y la semilla $k$ de un método no tiene ninguna relación con la semilla $k$ de otro. Por eso no se usan el test de rangos con signo de Wilcoxon ni el de Friedman, que necesitan datos emparejados por bloques. Tampoco se puede suponer normalidad (hay muchos ceros exactos, la voraz es constante y las distribuciones son asimétricas), así que se usan tests no paramétricos. Para cada $p$, por separado:

1. **Kruskal-Wallis** (Kruskal y Wallis, 1952) comprueba si algún método se distribuye de forma distinta a los demás.
2. **Test de suma de rangos de Wilcoxon**, equivalente al test U de Mann-Whitney (Wilcoxon, 1945; Mann y Whitney, 1947), bilateral, para cada una de las 15 parejas de métodos.
3. **Corrección de Holm** (Holm, 1979) sobre esas 15 comparaciones. Haciendo 15 tests al 5 % sin corregir, la probabilidad de obtener algún falso positivo sería muy alta.
4. **Tamaño del efecto $\hat A_{12}$** de Vargha y Delaney (2000), adaptado a minimización: la probabilidad de que una ejecución del método A dé menor coste que una del método B, contando los empates como medio. $\hat A_{12} = 0{,}5$ significa que no hay diferencia, y cuanto más se aleja de 0,5, mayor es. Completa al p-valor, que con 30 ejecuciones puede salir significativo para diferencias muy pequeñas.

Se usa $\alpha = 0{,}05$. Kruskal-Wallis rechaza que todos los métodos sean iguales en los tres casos ($H$ = 149, 135 y 149; $p < 10^{-26}$). Por parejas:

- Todos los métodos son significativamente mejores que el azar, y BL-azar, BL-voraz, RS y AG lo son también frente a la voraz, en los tres valores de $p$ (p-valor corregido $\le 2{,}9\cdot10^{-10}$; $\hat A_{12} \ge 0{,}96$ en todas estas comparaciones, tomando como primer método el mejor; `results/tests_estadisticos.csv` las guarda en el orden contrario, con valores $\le 0{,}04$).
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

- **Las dos búsquedas locales son significativamente mejores que RS y que AG en los tres valores de $p$**, con $\hat A_{12}$ entre 0,69 y 0,95: tomando al azar una ejecución de cada método, la búsqueda local da menor coste entre el 69 % y el 95 % de las veces.
- **La solución de partida solo importa con $p=30$**, y entonces es mejor empezar al azar: la voraz consume 8.385 evaluaciones y deja menos presupuesto a la búsqueda. Con $p=10$ y $p=20$, la diferencia entre BL-azar y BL-voraz no es significativa, aunque sus medias sean distintas.
- **RS y AG solo se distinguen con $p=30$**, a favor de RS.
- **Las diferencias son significativas, pero pequeñas en términos absolutos.** La mayor entre métodos de mejora, BL-azar frente a AG con $p=30$, es de 0,73 puntos de gap: unos 1,6 segundos de viaje medio por habitante. Además, estos resultados valen para este presupuesto y estos parámetros. El apartado 9 discute por qué.
### 8.3 Extensión: eficiencia frente a equidad

La p-mediana optimiza la **eficiencia** (el tiempo medio) y la cobertura máxima, una forma de **equidad** (que mucha gente tenga un cargador cerca). Este apartado estudia cuánto se pierde en un criterio al optimizar el otro (`scripts/11_eficiencia_equidad.py`; resultados en `results/indicadores_equidad.csv` y `results/frente_pareto_p10.csv`).

#### Indicadores de las soluciones óptimas

**Tabla 8.3.1.** Indicadores de eficiencia y equidad de las soluciones óptimas de cada modelo. El percentil 95 es el tiempo que no supera el 95 % de la población; el tiempo máximo, el de la sección peor atendida.

| $p$ | Modelo | Tiempo medio | Cubierto ≤ 10 min | Cubierto ≤ 15 min | Población a más de 20 min | Percentil 95 | Tiempo máximo |
|---|---|---|---|---|---|---|---|
| 10 | p-mediana | **5,71** | 88,0 % | 94,4 % | **2,7 %** | 16,3 | **35,6** |
| 10 | cobertura máxima | 6,37 | **90,6 %** | **94,8 %** | 2,9 % | **15,6** | 56,7 |
| 20 | p-mediana | **4,27** | 93,5 % | 96,7 % | 1,4 % | 11,3 | 35,6 |
| 20 | cobertura máxima | 5,34 | **96,4 %** | **97,5 %** | **1,1 %** | **9,8** | 35,6 |
| 30 | p-mediana | **3,63** | 94,3 % | 97,9 % | **0,4 %** | 10,4 | **24,4** |
| 30 | cobertura máxima | 4,96 | **97,7 %** | **98,7 %** | 0,6 % | **9,5** | 25,5 |

Tiempos en minutos; en negrita, el mejor de cada pareja.

- **Cada modelo gana en su criterio.** La cobertura máxima cubre entre 2,6 y 3,4 puntos más de población a 10 minutos, a cambio de entre 0,66 y 1,34 minutos más de tiempo medio.
- **"Equidad" depende de cómo se mida.** Con $p = 10$, la cobertura máxima deja a más gente cerca y mejora el percentil 95, pero su sección peor atendida está a **56,7 minutos**, frente a 35,6 con la p-mediana: es La Aldea (apartado 8.1). Si equidad significa que mucha gente tenga el servicio cerca, gana la cobertura; si significa que nadie quede abandonado, gana la p-mediana. Ninguno de los dos modelos optimiza este segundo criterio. Para eso haría falta el **p-centro**, que minimiza el tiempo máximo (apartado 10).
- Con $p = 20$ y 30 hay cargadores suficientes para llegar a toda la isla, y la diferencia en el peor caso casi desaparece.

#### Frente de Pareto ($p = 10$)

Con la ε-restricción (apartado 4.4) se resolvió la p-mediana exigiendo cinco niveles de cobertura mínima, entre el 88,0 % (la de la p-mediana sin restricción) y el 90,6 % (la máxima posible con 10 cargadores). Los cinco puntos son óptimos demostrados.

**Tabla 8.3.2.** Frente de Pareto eficiencia-equidad con $p = 10$.

| Cobertura mínima exigida (ε) | Cobertura obtenida | Tiempo medio | Tiempo máximo |
|---|---|---|---|
| 88,0 % | 88,0 % | 5,71 min | 35,6 min |
| 88,7 % | 88,7 % | 5,75 min | 35,6 min |
| 89,3 % | 89,5 % | 5,91 min | 35,6 min |
| 89,9 % | 90,0 % | 6,05 min | 57,9 min |
| 90,6 % (máxima exacta) | 90,6 % | 6,25 min | 57,9 min |

![Frente de Pareto eficiencia-equidad con p = 10](../figures/frente_pareto_p10.png)

- **El primer paso es casi gratis.** Pasar del 88,0 % al 88,7 % de cobertura (unas 6.200 personas más) solo sube el tiempo medio 0,04 minutos. A partir de ahí cada tramo cuesta bastante más: 0,15 minutos para llegar al 89,5 %, otros 0,15 para el 90,0 % y 0,19 para el 90,6 %. Con solo cinco puntos no se puede situar el codo con precisión; lo que sí muestran es que el coste de cubrir más crece mucho tras el primer tramo.
- **El abandono de La Aldea tiene un umbral.** En los puntos calculados hasta el 89,5 % de cobertura, el peor tiempo se mantiene en 35,6 minutos; en el del 90,0 % ya se ha quitado el cargador del oeste y el peor tiempo salta a casi una hora. El umbral está, por tanto, en algún punto entre el 89,5 % y el 90,0 %. Un planificador que quiera más cobertura sin abandonar a nadie debería quedarse en torno al 89,5 %.
- **La solución de cobertura máxima del apartado 8.1 está dominada en los dos objetivos del frente.** Cubre a las mismas personas que el último punto (el 90,6 %, la cobertura máxima exacta), pero con 6,37 minutos de tiempo medio frente a **6,25**. Con 10 cargadores hay varias formas de alcanzar la cobertura máxima, y el modelo 4.3, que solo mira la cobertura, devolvió una peor en tiempo medio. Eso sí, no es peor en todo: su sección peor atendida está a 56,7 minutos, frente a 57,9 en el punto del frente. Vuelve a aparecer que la equidad depende de cómo se mida. Aun así, es un argumento práctico para la ε-restricción: entre las soluciones con la misma cobertura, elige la de menor tiempo medio en lugar de una cualquiera.

#### Sensibilidad al umbral $T$

El umbral de 10 minutos es una elección nuestra. `scripts/16_sensibilidad_umbral.py` resuelve de forma exacta la cobertura máxima con $T = 5$, 10, 15 y 20 minutos y calcula, con el mismo umbral, cuánto cubre la p-mediana óptima (que no depende de $T$) y el techo con los 294 candidatos abiertos (`results/sensibilidad_umbral.csv`).

**Tabla 8.3.3.** Cobertura máxima según el umbral $T$. Las dos últimas columnas son de la solución de cobertura máxima que devuelve el resolutor.

| $T$ | $p$ | Cobertura máxima | Cobertura de la p-mediana | Techo (294 abiertos) | Tiempo medio | Tiempo máximo |
|---|---|---|---|---|---|---|
| 5 | 10 | 66,1 % | 59,0 % | 91,2 % | 6,32 min | 59,1 min |
| 5 | 20 | 79,6 % | 75,6 % | 91,2 % | 5,04 min | 56,3 min |
| 5 | 30 | 85,5 % | 78,2 % | 91,2 % | 4,12 min | 38,0 min |
| 10 | 10 | 90,6 % | 88,0 % | 97,7 % | 6,37 min | 56,7 min |
| 10 | 20 | 96,4 % | 93,5 % | 97,7 % | 5,34 min | 35,6 min |
| 10 | 30 | 97,7 % | 94,3 % | 97,7 % | 4,96 min | 25,5 min |
| 15 | 10 | 97,6 % | 94,4 % | 99,5 % | 7,89 min | 38,0 min |
| 15 | 20 | 99,5 % | 96,7 % | 99,5 % | 6,81 min | 27,0 min |
| 15 | 30 | 99,5 % | 97,9 % | 99,5 % | 5,34 min | 27,0 min |
| 20 | 10 | 99,3 % | 97,3 % | 99,8 % | 10,33 min | 35,6 min |
| 20 | 20 | 99,8 % | 98,6 % | 99,8 % | 6,81 min | 22,1 min |
| 20 | 30 | 99,8 % | 99,6 % | 99,8 % | 10,17 min | 22,1 min |

- **Con $T = 5$ el umbral es demasiado estricto** para una isla con tanto territorio disperso: ni abriendo los 294 candidatos se cubre más del 91,2 %. Es también donde más se separan los dos modelos (entre 4,0 y 7,3 puntos de cobertura).
- **Con $T = 15$ o 20 la cobertura se satura a partir de 20 cargadores.** Con $p = 20$ y $p = 30$ ya se alcanza el techo, y la propia p-mediana cubre entre el 96,7 y el 99,6 %: el criterio deja de distinguir entre soluciones. Con $p = 10$ todavía separa a los dos modelos (3,2 puntos con $T = 15$ y 1,9 con $T = 20$). Con $T = 10$ el modelo sigue discriminando y el techo (97,7 %) se alcanza justo con $p = 30$, lo que respalda haber elegido 10 minutos para el resto del trabajo.
- **Cuando hay empates en la cobertura máxima, el tiempo medio es arbitrario.** Con $T = 20$, la solución devuelta con $p = 30$ tiene un tiempo medio de 10,17 minutos, peor que la de $p = 20$ (6,81): las dos cubren el 99,8 %, y el modelo 4.3 no tiene ningún motivo para preferir la que está más cerca de la gente. Con $p = 10$ llega a 10,33 minutos, casi el doble que la p-mediana (5,71). Es el mismo fenómeno que aparece con $T = 10$ y $p = 10$ en el frente de Pareto, pero mucho más acusado, y es otro argumento para no usar la cobertura máxima sola, sino combinada con el tiempo medio, como hace la ε-restricción.

### 8.4 Comparación con la red de cargadores actual

¿Qué tal está colocada la red que existe hoy? `scripts/13_red_actual.py` calcula, con la misma red de carreteras y el mismo método que la matriz del apartado 7.3, el tiempo de cada sección a los **48 cargadores registrados en OpenStreetMap**, y lo compara con 48 cargadores colocados en nuestros candidatos: con el óptimo exacto ($p = 48$, 337 s) y con la búsqueda local BL-voraz (30 semillas).

**Tabla 8.4.1.** Red actual frente a la red optimizada con el mismo número de cargadores (`results/comparacion_red_actual.csv`).

| Red | Tiempo medio | Cubierto ≤ 10 min | Población a más de 20 min | Percentil 95 | Tiempo máximo |
|---|---|---|---|---|---|
| Actual (48 en OSM) | 5,25 min | 85,6 % | 1,8 % | 15,2 min | 34,2 min |
| Óptima exacta (48) | **2,99 min** | **96,5 %** | **0,3 %** | **8,3 min** | **24,4 min** |
| BL-voraz (48, la mejor de 30 semillas) | 3,01 min | 96,5 % | 0,3 % | 8,3 min | 24,4 min |

![Red actual frente a la red optimizada](../figures/red_actual_vs_optimizada.png)

- **Con los mismos 48 cargadores bien colocados, el tiempo medio bajaría un 43 %** (de 5,25 a 2,99 minutos) y la cobertura a 10 minutos pasaría del 85,6 % al 96,5 %.
- **Con 13 cargadores bien colocados** (encontrados con BL-voraz) ya se iguala el tiempo medio de los 48 actuales: 5,11 minutos frente a 5,25; con 12, BL-voraz da 5,26. Es una cota heurística: muestra que 13 bastan, no que 12 no puedan bastar con el óptimo exacto (`results/red_actual_resumen.csv`).
- **La búsqueda local sigue funcionando con $p = 48$**, pero se aleja algo más del óptimo: gap medio del 0,87 % y peor del 1,40 % (`results/red_actual_resumen.csv`), frente al 0–0,5 % con $p \le 30$. Coincide con la tendencia del apartado 8.2: cuanto mayor es $p$, mayor es la vecindad y más le cuesta llegar al óptimo con el mismo presupuesto.
- **La red actual no está diseñada como un conjunto.** Los cargadores se concentran en la capital y el noreste, y el sur y el oeste quedan lejos de todos.

**Matiz importante.** Esta comparación es con la red **registrada en OpenStreetMap**, que no tiene ningún cargador en San Bartolomé de Tirajana (Maspalomas) ni en Ingenio (apartado 7.5). La red real es, casi con seguridad, mejor que la de la tabla, sobre todo en el sur. Las cifras sirven para ilustrar cuánto puede aportar la optimización, no como evaluación de la red real.

## 9. Discusión
Todas las cifras de este apartado salen de `results/resumen_metodos.csv`, `results/tests_estadisticos.csv` (30 semillas por método y valor de *p*, presupuesto de 20.000 evaluaciones), `data/processed/optimo_pmediana.csv`, `results/indicadores_equidad.csv`, `results/frente_pareto_p10.csv` y `results/comparacion_red_actual.csv`. El gap es la diferencia relativa con el óptimo exacto.

**Qué método funciona mejor.** En nuestras instancias, la **búsqueda local de Teitz-Bart** es el mejor método heurístico:

| Gap medio (%) | Azar | Voraz | BL-azar | BL-voraz | RS | AG |
|---|---|---|---|---|---|---|
| *p* = 10 | 13,95 | 1,70 | 0,12 | **0,00** | 0,13 | 0,18 |
| *p* = 20 | 21,45 | 3,47 | 0,34 | **0,29** | 0,56 | 0,67 |
| *p* = 30 | 23,58 | 3,82 | **0,32** | 0,49 | 0,76 | 1,05 |

- Con *p* = 10, BL-voraz alcanza el óptimo en las 30 ejecuciones y BL-azar en 28. El genético lo alcanza en 14 y el recocido en 10.
- Con *p* = 20 y *p* = 30, ningún método llega de forma sistemática al óptimo. Aun así, las dos búsquedas locales quedan por delante de las dos metaheurísticas, con diferencias significativas tras la corrección de Holm en los tres valores de *p* (apartado 8.2).
- Entre las metaheurísticas, el recocido y el genético no muestran diferencias significativas con *p* = 10 y *p* = 20. Con *p* = 30 el recocido es mejor (Â₁₂ = 0,70).
- Todos los métodos de mejora quedan en torno al 1 % de gap medio o por debajo. Desde el punto de vista práctico, la diferencia entre ellos es de pocas centésimas de minuto por habitante.

**Por qué gana la búsqueda local aquí.**

- **Tamaño del vecindario.** El vecindario de intercambio tiene *p*·(294 − *p*) soluciones: 2.840 con *p* = 10. Con 20.000 evaluaciones, la búsqueda local puede recorrerlo de forma sistemática varias veces; como usa primera mejora (apartado 5.2), acepta el primer intercambio que mejora sin evaluar el vecindario completo. Las metaheurísticas, en cambio, eligen vecinos o hijos al azar, y el recocido además gasta parte del presupuesto en aceptar empeoramientos.
- **Forma del problema.** Con *p* = 10, el paisaje de la p-mediana parece tener pocos óptimos locales malos: BL-azar, que parte de soluciones aleatorias, llega al óptimo en 28 de 30 ejecuciones. Cuando la búsqueda local casi no se atasca, la capacidad del recocido para escapar de óptimos locales aporta poco y cuesta evaluaciones. Con *p* = 20 ya no es así: de las 24 ejecuciones de BL-azar que confirman un óptimo local, 18 se quedan en uno que no es el global, y lo mismo pasa en 6 de las 7 de BL-voraz. Ahí sí tendría sentido escapar de esos óptimos, con un multiarranque o una búsqueda de vecindad variable (apartado 10).
- **Crecimiento con *p*.** Con *p* = 30 el vecindario tiene 7.920 soluciones. La columna `optimo_local` de los experimentos indica que ninguna búsqueda local llega a confirmar un óptimo local con *p* = 30 (frente a todas con *p* = 10): el presupuesto se agota antes. Ahí hay margen para que una metaheurística mejore, pero con este presupuesto el recocido no lo aprovecha: la diferencia con BL-azar crece con *p*, tanto en términos relativos (el gap medio del RS es 1,1, 1,67 y 2,37 veces el de BL-azar para *p* = 10, 20 y 30) como absolutos (de 0,01 a 0,44 puntos). Con un vecindario más grande, muestrear vecinos al azar pierde frente a recorrerlo de forma sistemática.
- **Punto de partida.** La voraz sola queda a un 1,7–3,8 % del óptimo, pero es un buen punto de partida: con *p* = 10, BL-voraz alcanza siempre el óptimo. La línea base aleatoria queda a un 14–24 %, lo que muestra que elegir bien importa mucho.

**Robustez.** El método más estable entre ejecuciones es BL-voraz: su peor gap es del 0,00 %, 0,65 % y 1,06 % para *p* = 10, 20 y 30, y tiene la menor desviación típica en los tres casos. Su único componente aleatorio es el orden de exploración, porque siempre parte de la misma solución voraz. El recocido (peor gap 0,55 %, 1,41 % y 1,62 %) y el genético (0,72 %, 1,37 % y 1,78 %) quedan por detrás. BL-azar es el que más puede fallar en una mala ejecución con *p* = 10 (2,06 % de peor gap), porque depende de la solución inicial.

**Heurísticas frente al método exacto.** La programación entera da el óptimo garantizado, pero tarda entre 288 y 402 s según *p*. Las heurísticas tardan, de media, unos 3 s como mucho, medidos en otro equipo (apartado 8.1), de modo que la comparación vale en orden de magnitud (el más lento es el genético con *p* = 30: 3,13 s) y quedan en torno al 1 % del óptimo o por debajo. Para esta isla y estos tamaños, el método exacto es viable y es la referencia correcta. Las heurísticas serían necesarias con más candidatos, con más secciones (por ejemplo, todo el archipiélago) o para análisis que requieran resolver el problema muchas veces.

**Eficiencia frente a equidad.** Minimizar el tiempo medio no es lo mismo que servir bien a todos:

- Con *p* = 10, la solución de cobertura máxima deja al 90,6 % de la población a menos de 10 minutos de un cargador, frente al 88,0 % de la p-mediana. A cambio, sube el tiempo medio de 5,71 a 6,37 min y el máximo de 35,6 a 56,7 min.
- El frente de Pareto muestra que, para pasar del 88,0 % al 90,6 % de cobertura, el tiempo medio sube de 5,71 a 6,25 min, un 9 % más.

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

### Conclusiones

1. **La localización de cargadores en Gran Canaria se puede plantear y resolver como un problema de optimización con datos abiertos.** Con la población del Censo 2021, los puntos de interés y la red de carreteras de OpenStreetMap se ha construido un modelo de 582 secciones y 294 candidatos, con tiempos de viaje reales por carretera. Usar la red, y no la distancia en línea recta, es imprescindible en una isla con barrancos.
2. **Para este tamaño, el método exacto es viable.** La programación lineal entera da el óptimo demostrado de la p-mediana en 5–7 minutos y el de la cobertura máxima en menos de un segundo, y sirve de referencia para medir los métodos aproximados.
3. **Entre los métodos aproximados, la búsqueda local de Teitz y Bart es la mejor en este problema.** Con 20.000 evaluaciones queda a menos de un 0,5 % de media del óptimo, lo alcanza en las 30 ejecuciones con $p = 10$ si parte de la solución voraz (en 28 si parte al azar) y tarda menos de medio segundo. Es significativamente mejor que el recocido simulado y que el algoritmo genético en los tres tamaños, aunque las diferencias absolutas son pequeñas (menos de un punto de gap). La heurística voraz sola se queda a un 1,7–3,8 % y la búsqueda aleatoria, a un 14–24 %.
4. **Eficiencia y equidad están en conflicto, y "equidad" no tiene una sola definición.** Maximizar la cobertura a 10 minutos aumenta el tiempo medio y puede abandonar a las zonas aisladas: con 10 cargadores, la cobertura máxima deja La Aldea de San Nicolás a casi una hora. En el frente de Pareto, el primer tramo (del 88,0 al 88,7 % de cobertura) casi no cuesta eficiencia, y hasta el 89,5 % se gana cobertura sin abandonar a nadie; a partir de ahí cada punto cuesta más y La Aldea queda a casi una hora. Cuando hay varias soluciones con la cobertura máxima, el modelo de cobertura elige una cualquiera, a veces con un tiempo medio mucho peor (hasta 10 minutos con un umbral de 20); la ε-restricción evita ese problema.
5. **La optimización puede aportar mucho a la red real.** Con los mismos 48 cargadores que registra OpenStreetMap, bien colocados, el tiempo medio bajaría un 43 % y la cobertura a 10 minutos pasaría del 86 % al 96 %. Esta comparación sobrestima la mejora, porque OSM no registra los cargadores de Maspalomas ni de Ingenio.

### Trabajo futuro

- **p-centro y modelos de equidad.** Minimizar el tiempo de la sección peor atendida, o combinarlo con la p-mediana, para que ninguna zona quede abandonada.
- **Capacidad y demanda realista.** Añadir capacidades a los cargadores (p-mediana capacitada) y estimar la demanda con datos de vehículos eléctricos, de desplazamientos diarios y de población turística, muy relevante en el sur.
- **Demanda en flujos.** Modelar los trayectos en lugar de la población residente, como el modelo de Kuby y Lim (2005), para captar a quien recarga de camino: en Gran Canaria, por ejemplo, los desplazamientos entre la capital y el sur turístico.
- **Tiempos con tráfico** y velocidades reales en lugar de imputadas.
- **Datos de cargadores más completos**, contrastando OpenStreetMap con otras fuentes como Open Charge Map, para que la comparación con la red actual sea fiable.
- **Mejores métodos aproximados.** Evaluación incremental de los intercambios, que permitiría muchas más evaluaciones por segundo; multiarranque o búsqueda de vecindad variable a partir de la búsqueda local; y ajuste sistemático de los parámetros del recocido y del genético.
- **Instancias mayores**, como todo el archipiélago o con más candidatos, donde el método exacto dejaría de ser viable y las heurísticas serían imprescindibles.
- **Algoritmos evolutivos multiobjetivo** (por ejemplo, NSGA-II) para obtener el frente eficiencia-equidad completo sin resolver un modelo exacto por cada punto.

## 11. Uso de la inteligencia artificial
Cada autor declara por separado cómo ha usado la inteligencia artificial: herramientas, para qué, ejemplos de peticiones, errores detectados y una valoración.

### Pablo Castillo Garcerá

**Herramienta.** Claude Code (aplicación de escritorio para Windows, modelo Claude Opus 5.5, de Anthropic), con acceso a la carpeta de la asignatura en mi ordenador. Podía leer los PDF de la asignatura, escribir y ejecutar código Python, usar git y buscar en la web. La usé en una misma conversación durante todo el proyecto, del 7 de octubre al 16 de diciembre, en sesiones cortas. Al final usé además otra conversación con Claude, independiente de la primera, solo para revisar la memoria.

**Para qué la usé.**

- **Elegir el proyecto y planificarlo.** Quería hacer el proyecto sobre Gran Canaria, y antes había consultado en otra conversación su alcance y si era viable hacerlo de forma individual. En esta herramienta le pasé el catálogo de propuestas y la guía docente con mis condiciones (un proyecto individual, interesante y con datos reales que yo pudiera entender) y confirmó que la D4 aplicada a Gran Canaria encajaba. Decidí hacer el proyecto en sesiones cortas para ir entendiendo cada paso. Con eso preparó un plan de sesiones de una hora hasta diciembre, que fuimos ajustando a mis exámenes y entregas.
- **Datos.** Buscó las fuentes (el fichero de indicadores del Censo 2021 y el servicio de cartografía del INE, la Overpass API de OpenStreetMap y OSMnx) y escribió los scripts `01` a `06`. Yo comprobé los resultados con lo que conozco de la isla: que la población total fuera la oficial, que la sección de un solo habitante fuera la zona industrial de Arinaga y que los tiempos a Maspalomas, Telde y Tejeda fueran realistas.
- **Formulación y métodos exactos.** Me explicó la p-mediana, la cobertura máxima y la ε-restricción antes de programarlas, y escribió `src/modelo.py`, `src/exacto.py`, `src/red.py` y los scripts `07`, `08`, `09`, `11`, `13`, `15` y `16`.
- **Coordinar el grupo.** A mediados de noviembre, con los datos, la formulación y el método exacto ya terminados, Adrián y Joel se incorporaron al proyecto. Como la base común estaba hecha, el reparto fue directo: Adrián, las heurísticas y los experimentos; Joel, las metaheurísticas; yo, el método exacto y las extensiones. La IA me ayudó a definir una forma común para todos los métodos y a preparar las instrucciones de partida, y revisó cada *pull request* de mis compañeros ejecutándolo en una copia aparte del repositorio (soluciones válidas, presupuesto, reproducibilidad y que no bajara del óptimo). También comprobó con los datos las cifras de sus apartados.
- **Memoria y README.** Redactó un primer borrador de mis apartados (1, 2, 4, 5.1, 6, 7, 8.1, 8.3, 8.4 y 10) y del README, con todas las cifras sacadas de `data/processed/` y `results/`. Los revisé antes de darlos por buenos.
- **Revisión final.** Con la memoria terminada, pedí a otra conversación con Claude, que no conocía el proyecto, que buscara incongruencias. Antes de cambiar nada, cada observación se comprobó con los datos. Se corrigieron las que eran ciertas: una afirmación de dominancia que no se cumplía, una conclusión sobre los óptimos locales que solo valía para $p = 10$ y varias cifras que no estaban en `results/`. Se descartó una que no lo era: los tiempos del recocido estaban bien. Además, a raíz de esa revisión se añadieron tres análisis: un estado del arte más reciente, la sensibilidad al umbral y la relajación lineal.
- **Git.** Los commits, la revisión y la unión de las ramas de mis compañeros.

**Ejemplos de peticiones.** Las peticiones reales solían ser cortas, porque toda la conversación tenía el contexto del proyecto (el plan de sesiones, los datos y el código) y no hacía falta repetirlo cada vez. Aquí las resumo explicando qué pedía con cada una.

- Al empezar muchas sesiones, que comparara el estado del repositorio con el plan y la agenda y me resumiera lo pendiente: la sesión que tocaba, un *pull request* de mis compañeros por revisar o una entrega de otra asignatura que chocaba con el plan. Con ese resumen decidía yo qué hacer ese día y qué sesiones mover.
- Que uniera el *pull request* de Joel con el recocido simulado y empezáramos la sesión 12, una vez revisado con ella que todo estaba bien. Antes de unir cada parte comprobábamos que encajaba con la de los demás: misma forma común, mismos datos y resultados coherentes con el óptimo exacto. Cuando eso se cumplía, daba el visto bueno y pasábamos a lo siguiente; en este caso, la sesión 12 del plan, la extensión de eficiencia frente a equidad.
- Que verificara las referencias bibliográficas para que no se colara ningún dato incorrecto, al cerrar la memoria. Sabía que inventar citas o atribuir a un artículo algo que no dice es un error típico de estas herramientas, así que no quería dar ninguna por buena sin comprobarla. Comprobó las 23 referencias que había entonces en Crossref y en sus fuentes originales; encontró una referencia que no se citaba en el texto y una cifra atribuida a un artículo que no se podía verificar, y se corrigieron. Las tres que se añadieron después (Kuby y Lim, 2005; Kchaou-Boujelben, 2021; Metais et al., 2022) las buscó tras la revisión final: comprobó sus datos en Crossref y contrastó con su resumen lo que decimos de cada una. Comprobar que existen no basta, así que en el grupo nos repartimos las referencias para consultarlas. Yo leí las nueve que me tocaron: Boeing (2017), Church y ReVelle (1974), Dijkstra (1959), Haimes, Lasdon y Wismer (1971), Hakimi (1964), Huangfu y Hall (2018), Kariv y Hakimi (1979), Mitchell, O'Sullivan y Dunning (2011) y ReVelle y Swain (1970).
- «Dame un prompt para otro chat para que revise incongruencias». Quería que la memoria la revisara alguien que no hubiera participado en escribirla, así que le pedí unas instrucciones para otra conversación sin el contexto del proyecto. Con la revisión hecha, le pedí que hiciera los cambios: solo se aplicaron las observaciones que se confirmaron con los datos.

**Errores detectados.**

- **Formato de los títulos.** Dos veces aplicó el formato de miles (`replace(",", ".")`) a toda la frase en lugar de solo al número, y salía un punto donde iba una coma. Lo vimos al revisar la figura y la salida, y se corrigió.
- **Supuso cosas que no eran ciertas.** Esperaba que la Overpass API aceptara cualquier petición (devolvía error 406 sin un identificador propio) y escribió el modelo exacto con la interfaz de PuLP que conocía, que había cambiado en la versión 4. En los dos casos el código falló al ejecutarlo y lo adaptó tras consultar la interfaz real.
- **Una cifra mal en los mensajes al grupo.** Dijo que con $p = 10$ había unas $10^{17}$ soluciones, y esa cifra llegó a los mensajes de partida de mis compañeros. Al escribir la formulación la calculó y son $1{,}1\cdot10^{18}$. Adrián lo detectó también en un apartado de la memoria.
- **Una predicción equivocada.** Esperaba que la cobertura máxima protegiera a las zonas aisladas, y los resultados mostraron lo contrario (abandona La Aldea). Lo tomamos como resultado del trabajo (apartado 8.3).
- **Una descripción hecha a ojo.** En el borrador del apartado 8.1 describió dónde caían los cargadores mirando el mapa y le faltaba uno. Al comprobarlo con los datos se corrigió.
- **Un redondeo que cambiaba una conclusión.** En el frente de Pareto, el último valor de ε se tomó del CSV redondeado a seis decimales. Ese punto cubría a una persona menos que la cobertura máxima, y con él la memoria afirmaba que la solución de cobertura máxima estaba dominada "en todo", lo que no era cierto. Lo detectó la revisión final; se recalculó con el valor exacto y se corrigió el texto (apartado 8.3).
- **Git.** Al corregir el autor de un commit le cambió la hora sin querer, y lo deshizo. Además, varios commits salieron con mi otra cuenta de GitHub porque había cambiado mi configuración de git, y tuvimos que corregir el autor.

**Valoración.** Me ha permitido hacer un proyecto bastante más completo de lo que habría hecho solo, y repartirlo en sesiones a lo largo de dos meses en lugar de hacerlo todo al final. Lo más útil fue que explicara cada paso antes de hacerlo y que comprobara los resultados con datos conocidos o con el óptimo exacto. Lo que más hay que vigilar son las cifras y las afirmaciones: varios errores solo se vieron al contrastarlos con los datos. He revisado el código y el texto para poder explicar cada parte del proyecto.

### Adrián Rodríguez Pérez

**Herramienta.** Claude Code (aplicación de escritorio para Windows, modelo Claude Opus 5.5, de Anthropic), con acceso a la carpeta del repositorio en mi ordenador. Podía leer y escribir ficheros, ejecutar Python, git y la herramienta de línea de órdenes de GitHub, y consultar Crossref y la web para verificar referencias. La usé en una misma conversación entre el 20 de noviembre y el 3 de diciembre.

**Para qué la usé.**

- **Preparar el entorno**: clonar el repositorio, crear el entorno virtual y comprobar que `scripts/07_soluciones_aleatorias.py` reproducía exactamente las cifras de Pablo.
- **Entender antes de programar**: le pedí que me explicara `src/modelo.py` y los datos. Antes de cada método me proponía un diseño con sus decisiones (primera o mejor mejora, solución inicial, qué hacer si no alcanza el presupuesto, cómo contar el historial) y no programaba nada hasta que yo lo aprobaba.
- **Implementación**: escribió `busqueda_aleatoria`, `voraz` y `busqueda_local` en `src/heuristicas.py` y los scripts `10_experimentos.py` y `12_graficas.py`. Cada método se probó con scripts de comprobación aparte: presupuesto, historial, reproducibilidad con semillas y que ningún coste bajara del óptimo.
- **Estadística**: propuso los tests no emparejados (Kruskal-Wallis, Mann-Whitney, Holm y $\hat A_{12}$) y me explicó por qué no encajaban el Wilcoxon emparejado ni Friedman.
- **Gráficas**: generó las figuras, las revisó mirando las imágenes y corrigió lo que fallaba.
- **Memoria**: redactó un primer borrador de los apartados 5.2 y 8.2 y de esta declaración, con todas las cifras sacadas de `results/`, y verificó en Crossref que las referencias nuevas existen y que sus datos son correctos (Holm, 1979, que no tiene DOI, en otra fuente). Solo se citan para los métodos que aplicamos. Después revisamos el texto juntos, apartado por apartado. Además, leí el resumen de las seis referencias que me tocaron en el reparto del grupo (Holm, 1979; Kruskal y Wallis, 1952; Mann y Whitney, 1947; Teitz y Bart, 1968; Vargha y Delaney, 2000; Wilcoxon, 1945) y comprobé que dicen lo que pone la memoria.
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
- **Borrador de la memoria**: al revisarlo encontramos dos errores suyos. Afirmaba que en la voraz «con costes reales no hay empates», algo que no estaba demostrado (solo lo habíamos observado con nuestros datos). Y al clasificar el tamaño de los efectos en los tests contó mal (9 grandes de 12, cuando eran 10). Además, citaba tres referencias a las que atribuía contenido que no habíamos consultado, y presentaba unos umbrales para clasificar el tamaño del efecto sin haberlos comprobado en el artículo original. Corregimos lo primero y quitamos las referencias y los umbrales.
- **Cifras de otros documentos**: el número de soluciones con $p=10$ es $\binom{294}{10} \approx 1{,}1\cdot10^{18}$ y no $10^{17}$, como aparecía en mi propio enunciado inicial. Tampoco era cierto que la búsqueda local llegara al óptimo «casi siempre»: solo pasa con $p=10$.

**Valoración.** Me ha permitido avanzar rápido sin dejar de entender lo que hacía, porque la IA proponía el diseño y explicaba cada decisión antes de programar. Lo más útil fueron las comprobaciones automáticas: el problema del redondeo apareció porque el código verificaba que ningún resultado bajara del óptimo. Aun así, hay que revisar todo lo que produce: sus primeras figuras tenían fallos y los números siempre hay que contrastarlos con `results/`. He revisado el código y el texto para poder explicar cada decisión.

### Joel López Guillén

**Herramienta.** Claude Code (aplicación de escritorio, modelo Claude Opus 5.5, de Anthropic), con acceso al repositorio en mi ordenador: podía leer y escribir ficheros, ejecutar Python y git, y buscar en la web.

**Para qué la usé.**

- **Preparar el entorno**: clonar el repositorio, crear el entorno virtual y comprobar que los datos cargaban y que el óptimo de Pablo se reproducía con `src/modelo.py`.
- **Entender antes de programar**: le pedí que me explicara `src/modelo.py`, el recocido simulado y el algoritmo genético aplicados a nuestro problema antes de escribir código.
- **Implementación y tests**: escribió `recocido_simulado` y `algoritmo_genetico` en `src/metaheuristicas.py` y sus tests en `tests/test_metaheuristicas.py`. Primero los tests y después el código.
- **Diagnóstico**: medir por qué cada método quedaba lejos del óptimo, antes de cambiar nada.
- **Memoria**: buscar y verificar las referencias en bases bibliográficas (INFORMS, Springer, PubMed, RePEc, SAGE) y redactar un primer borrador de los apartados 3, 5.3 y 9 y de esta declaración, que después revisé. Al final leí el resumen de las nueve referencias que me tocaron en el reparto del grupo (Alp et al., 2003; Frade et al., 2011; Holland, 1975; Kchaou-Boujelben, 2021; Kirkpatrick et al., 1983; Kuby y Lim, 2005; Metais et al., 2022; Mladenović et al., 2007; Murray y Church, 1996), y así encontré la frase sobre Mladenović et al. que no se sostenía.
- **Git**: los commits y los pull requests de mi rama.

**Ejemplos de peticiones.**

- Entender el código de partida y los datos, avanzando poco a poco y sin hacer nada que yo no supiera explicar.
- Entender cómo se aplicaban el recocido simulado y el algoritmo genético a nuestro problema antes de programarlos. Cuando tuve la explicación de cada uno, di el visto bueno para implementarlo paso a paso, con los tests primero.
- Corregir el genético para que no evaluara soluciones repetidas, después de que la IA me explicara por qué ocurría y qué ventajas e inconvenientes tenía cambiarlo.

**Errores detectados.**

- **Recocido**: el primer diseño calibraba la temperatura final con la media de los empeoramientos y quedaba a un 4–6 % del óptimo. Al medir la distribución de los empeoramientos vimos que, al final de la ejecución, un empeoramiento pequeño se seguía aceptando casi la mitad de las veces. Lo corregimos calibrando con el empeoramiento mínimo (apartado 5.3). Antes descartamos otra hipótesis suya: que la causa fuera la temperatura inicial.
- **Genético**: la primera versión era válida pero claramente peor que el recocido. Al contar las evaluaciones, alrededor del 80 % eran soluciones repetidas (convergencia prematura). La corrección fue decisión mía, entre arreglarlo o dejarlo como resultado para la discusión.
- **Comprobaciones**: cada resultado se contrastó con el óptimo exacto de Pablo (ningún método puede bajar de él) y con la línea base aleatoria.
- **Fuentes de los números**: la IA avisó de que algunas cifras de desarrollo no estaban en `results/`, lo que va contra una norma del grupo.
- **Una afirmación sin respaldo en el apartado 3**: la IA atribuía a la revisión de Mladenović et al. (2007) una conclusión que había tomado de un resumen de terceros, no del artículo. Al contrastar las referencias con sus resúmenes no aparecía, y la quitamos.
- **Errores en la discusión, detectados por mis compañeros**:
  - Pablo vio que la IA había sacado una conclusión al revés: decía que la diferencia entre búsqueda local y recocido se reducía al crecer *p*, cuando crece.
  - Adrián encontró cinco afirmaciones que no cuadraban con los datos o con el resto de la memoria: que la búsqueda local elegía el mejor movimiento (usa primera mejora), que el recocido era el método más estable (lo es BL-voraz), dos tiempos de ejecución y el número de soluciones con *p* = 10 (1,1·10¹⁸, no 10¹⁷).
  - Al corregirlo, la IA encontró otro fallo propio: con el genético, ya no todos los métodos quedaban por debajo del 1 % de gap.

  Lo corregí todo tras comprobarlo con `results/`. La lección es que las afirmaciones de la IA sobre los datos hay que contrastarlas siempre con los CSV, no solo las cifras.

**Valoración.** Me ayudó sobre todo a entender los métodos y a medir antes de cambiar nada: los dos errores más importantes salieron de medir, no de suponer. Aun así, su primer diseño del recocido tenía un fallo que no habría visto sin comparar con el óptimo, así que sus propuestas hay que verificarlas siempre. He revisado el código y el texto para poder explicar cada decisión.

## 12. Referencias

- Alp, O., Erkut, E. y Drezner, Z. (2003). An efficient genetic algorithm for the p-median problem. *Annals of Operations Research*, 122, 21–42. https://doi.org/10.1023/A:1026130003508
- Boeing, G. (2017). OSMnx: New methods for acquiring, constructing, analyzing, and visualizing complex street networks. *Computers, Environment and Urban Systems*, 65, 126–139. https://doi.org/10.1016/j.compenvurbsys.2017.05.004
- Church, R. y ReVelle, C. (1974). The maximal covering location problem. *Papers of the Regional Science Association*, 32, 101–118. https://doi.org/10.1007/BF01942293
- Dijkstra, E. W. (1959). A note on two problems in connexion with graphs. *Numerische Mathematik*, 1, 269–271. https://doi.org/10.1007/BF01386390
- Frade, I., Ribeiro, A., Gonçalves, G. y Antunes, A. P. (2011). Optimal location of charging stations for electric vehicles in a neighborhood in Lisbon, Portugal. *Transportation Research Record*, 2252, 91–98. https://doi.org/10.3141/2252-12
- Haimes, Y. Y., Lasdon, L. S. y Wismer, D. A. (1971). On a bicriterion formulation of the problems of integrated system identification and system optimization. *IEEE Transactions on Systems, Man, and Cybernetics*, SMC-1(3), 296–297. https://doi.org/10.1109/TSMC.1971.4308298
- Hakimi, S. L. (1964). Optimum locations of switching centers and the absolute centers and medians of a graph. *Operations Research*, 12(3), 450–459. https://doi.org/10.1287/opre.12.3.450
- Holland, J. H. (1975). *Adaptation in Natural and Artificial Systems*. University of Michigan Press.
- Holm, S. (1979). A simple sequentially rejective multiple test procedure. *Scandinavian Journal of Statistics*, 6(2), 65–70. https://www.jstor.org/stable/4615733
- Huangfu, Q. y Hall, J. A. J. (2018). Parallelizing the dual revised simplex method. *Mathematical Programming Computation*, 10(1), 119–142. https://doi.org/10.1007/s12532-017-0130-5
- Instituto Nacional de Estadística. *Censo de Población y Viviendas 2021: indicadores por sección censal* y *cartografía de secciones censales 2021*. https://www.ine.es/censos2021/ (consultado el 10 de octubre de 2026).
- Kariv, O. y Hakimi, S. L. (1979). An algorithmic approach to network location problems. II: The p-medians. *SIAM Journal on Applied Mathematics*, 37(3), 539–560. https://doi.org/10.1137/0137041
- Kchaou-Boujelben, M. (2021). Charging station location problem: A comprehensive review on models and solution approaches. *Transportation Research Part C: Emerging Technologies*, 132, 103376. https://doi.org/10.1016/j.trc.2021.103376
- Kirkpatrick, S., Gelatt, C. D. y Vecchi, M. P. (1983). Optimization by simulated annealing. *Science*, 220(4598), 671–680. https://doi.org/10.1126/science.220.4598.671
- Kruskal, W. H. y Wallis, W. A. (1952). Use of ranks in one-criterion variance analysis. *Journal of the American Statistical Association*, 47(260), 583–621. https://doi.org/10.1080/01621459.1952.10483441
- Kuby, M. y Lim, S. (2005). The flow-refueling location problem for alternative-fuel vehicles. *Socio-Economic Planning Sciences*, 39(2), 125–145. https://doi.org/10.1016/j.seps.2004.03.001
- Mann, H. B. y Whitney, D. R. (1947). On a test of whether one of two random variables is stochastically larger than the other. *The Annals of Mathematical Statistics*, 18(1), 50–60. https://doi.org/10.1214/aoms/1177730491
- Metais, M. O., Jouini, O., Perez, Y., Berrada, J. y Suomalainen, E. (2022). Too much or not enough? Planning electric vehicle charging infrastructure: A review of modeling options. *Renewable and Sustainable Energy Reviews*, 153, 111719. https://doi.org/10.1016/j.rser.2021.111719
- Mitchell, S., O'Sullivan, M. y Dunning, I. (2011). *PuLP: A linear programming toolkit for Python*. Optimization Online. https://optimization-online.org/2011/09/3178/
- Mladenović, N., Brimberg, J., Hansen, P. y Moreno-Pérez, J. A. (2007). The p-median problem: A survey of metaheuristic approaches. *European Journal of Operational Research*, 179(3), 927–939. https://doi.org/10.1016/j.ejor.2005.05.034
- Murray, A. T. y Church, R. L. (1996). Applying simulated annealing to location-planning models. *Journal of Heuristics*, 2(1), 31–53. https://doi.org/10.1007/BF00226292
- OpenStreetMap contributors (2026). *OpenStreetMap*. Datos con licencia ODbL. https://www.openstreetmap.org
- ReVelle, C. S. y Swain, R. W. (1970). Central facilities location. *Geographical Analysis*, 2(1), 30–42. https://doi.org/10.1111/j.1538-4632.1970.tb00142.x
- Teitz, M. B. y Bart, P. (1968). Heuristic methods for estimating the generalized vertex median of a weighted graph. *Operations Research*, 16(5), 955–961. https://doi.org/10.1287/opre.16.5.955
- Vargha, A. y Delaney, H. D. (2000). A critique and improvement of the CL common language effect size statistics of McGraw and Wong. *Journal of Educational and Behavioral Statistics*, 25(2), 101–132. https://doi.org/10.3102/10769986025002101
- Wilcoxon, F. (1945). Individual comparisons by ranking methods. *Biometrics Bulletin*, 1(6), 80–83. https://doi.org/10.2307/3001968
