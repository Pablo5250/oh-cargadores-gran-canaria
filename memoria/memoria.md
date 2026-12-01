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
[Pablo]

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
[Pablo] p-mediana, cobertura máxima, ε-restricción. Tipo de problema.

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
[Pablo] Fuentes, preprocesado y limitaciones.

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
- Church, R. y ReVelle, C. (1974). The maximal covering location problem. *Papers of the Regional Science Association*, 32, 101–118. https://doi.org/10.1007/BF01942293
- Frade, I., Ribeiro, A., Gonçalves, G. y Antunes, A. P. (2011). Optimal location of charging stations for electric vehicles in a neighborhood in Lisbon, Portugal. *Transportation Research Record*, 2252, 91–98. https://doi.org/10.3141/2252-12
- Hakimi, S. L. (1964). Optimum locations of switching centers and the absolute centers and medians of a graph. *Operations Research*, 12(3), 450–459. https://doi.org/10.1287/opre.12.3.450
- Holland, J. H. (1975). *Adaptation in Natural and Artificial Systems*. University of Michigan Press.
- Kariv, O. y Hakimi, S. L. (1979). An algorithmic approach to network location problems. II: The p-medians. *SIAM Journal on Applied Mathematics*, 37(3), 539–560. https://doi.org/10.1137/0137041
- Kirkpatrick, S., Gelatt, C. D. y Vecchi, M. P. (1983). Optimization by simulated annealing. *Science*, 220(4598), 671–680. https://doi.org/10.1126/science.220.4598.671
- Mladenović, N., Brimberg, J., Hansen, P. y Moreno-Pérez, J. A. (2007). The p-median problem: A survey of metaheuristic approaches. *European Journal of Operational Research*, 179(3), 927–939. https://doi.org/10.1016/j.ejor.2005.05.034
- Murray, A. T. y Church, R. L. (1996). Applying simulated annealing to location-planning models. *Journal of Heuristics*, 2(1), 31–53. https://doi.org/10.1007/BF00226292
- ReVelle, C. S. y Swain, R. W. (1970). Central facilities location. *Geographical Analysis*, 2(1), 30–42.
- Teitz, M. B. y Bart, P. (1968). Heuristic methods for estimating the generalized vertex median of a weighted graph. *Operations Research*, 16(5), 955–961. https://doi.org/10.1287/opre.16.5.955
