# Clasificación de proyectos H2020 por área científica

Proyecto final de Tratamiento de Datos (CORDIS). Autores: Mónica, Izan y Sara.

El objetivo es predecir el área científica de un proyecto H2020 a partir de su resumen. Se
comparan tres representaciones del texto (TF-IDF, Word2Vec y BERT), una regresión logística,
una red propia en PyTorch y el fine-tuning de BERT y SciBERT, con dos niveles de la taxonomía
EuroSciVoc: 39 categorías (nivel 2) y 6 raíces (nivel 1).

Todas las decisiones se tomaron con validación y cada modelo elegido se evaluó una sola vez en
test. Las cifras proceden de las ejecuciones guardadas en `resultados/`.

**Índice:** [1. Problema y datos](#1-problema-y-datos) ·
[2. Análisis exploratorio](#2-análisis-exploratorio) ·
[3. Metodología](#3-metodología) ·
[4. Resultados en validación](#4-resultados-en-validación) ·
[5. Evaluación final en test](#5-evaluación-final-en-test) ·
[6. Extensión](#6-extensión) ·
[7. Conclusiones y limitaciones](#7-conclusiones-y-limitaciones) ·
[8. Reproducción](#8-reproducción) ·
[9. Contribuciones](#9-contribuciones) ·
[10. Fuentes y uso de IA](#10-fuentes-y-uso-de-ia)

## Contenido del repositorio

| Archivo | Contenido |
| --- | --- |
| `01_datos_y_representaciones.ipynb` | Etiquetas, análisis exploratorio, preprocesamiento, TF-IDF y Word2Vec |
| `02_modelos_y_extension.ipynb` | Regresión logística, red propia, extensión y su evaluación en test |
| `03_bert_y_comparacion.ipynb` | BERT congelado, fine-tuning, evaluación en test y comparación de todos los modelos |
| `funciones.py` | Funciones comunes a los tres cuadernos |
| `datos/` | Sitio para los Excel del enunciado y las cachés de vectores (no se suben) |
| `resultados/` | Particiones, métricas, predicciones, intervalos, errores y gráficas |

## 1. Problema y datos

El conjunto tiene 35.378 proyectos. La entrada es el resumen (`summary`) y la etiqueta se
construye con `euroSciVocCode` y el catálogo `SciVocCodes.xlsx`: recorremos los códigos de
cada proyecto en orden y nos quedamos con el primero que tenga una categoría de nivel 2 en su
camino, junto con su raíz de nivel 1.

Se conservan 31.982 proyectos (90,40 %). La diferencia con el 90,31 % del enunciado se
explica así: 3.326 proyectos no tienen ningún código y otros 70 solo tienen códigos de primer
nivel. Comprobamos que todos los códigos usados existen en el catálogo y que esos 70 no tienen
ninguna categoría de segundo nivel.

Partición: 60 % entrenamiento, 30 % validación y 10 % test, es decir, 19.189 / 9.594 / 3.199
proyectos, con semilla 42 y estratificada por la etiqueta de nivel 2. No hay proyectos
repetidos entre conjuntos. Se guarda en `resultados/particiones.csv` y la usan los tres
cuadernos.

## 2. Análisis exploratorio

### Descripción general

`projects.xlsx` tiene 35.378 filas y 19 variables: 13 de texto o categóricas, 2 numéricas
reales (`totalCost`, `ecMaxContribution`), 2 enteras (`projectID`, `rcn`) y 2 fechas
(`startDate`, `endDate`). `SciVocCodes.xlsx` tiene 1.013 términos de la taxonomía.

| Variable con ausentes | Ausentes | % |
| --- | ---: | ---: |
| `patentID` | 34.499 | 97,52 |
| `masterCall` | 20.358 | 57,54 |
| `publicationID` | 18.166 | 51,35 |
| `euroSciVocCode` | 3.326 | 9,40 |
| `startDate`, `endDate` | 11 | 0,03 |

El resumen no falta nunca. Los ausentes de `euroSciVocCode` son los proyectos sin etiqueta que
se descartan.

### Distribución de las categorías

![Distribución de proyectos por categoría de nivel 2](resultados/graficas/Monica_distribucion_clases.png)

Las clases están muy desbalanceadas. Las más grandes son *biological sciences* (3.464),
*computer and information sciences* (2.912) y *physical sciences* (2.613); la más pequeña,
*other medical sciences*, tiene 9 proyectos, unas 385 veces menos. Hay 5 categorías con menos
de 50 proyectos y 7 con menos de 100. En nivel 1 pasa lo mismo: *natural sciences* tiene
12.523 proyectos y *agricultural sciences*, 647.

Por eso usamos macro-F1 como métrica principal: da el mismo peso a todas las clases, mientras
que la accuracy puede ser alta aunque el modelo ignore las pequeñas. La accuracy se reporta
como complemento.

![Diez categorías de nivel 2 más frecuentes](resultados/graficas/Monica_top10categoriasNivel2.png)

### Longitud, año y país

![Longitud de los resúmenes](resultados/graficas/Monica_longitud_resumenes.png)

Los resúmenes tienen una media de unas 265 palabras y una mediana de 276; la mitad está entre
257 y 289. Hay texto suficiente para las tres representaciones.

![Proyectos por año de inicio](resultados/graficas/proyectos_por_anio_monica.png)

![Proyectos por país coordinador](resultados/graficas/Monica_proyectos_por_pais.png)

2019 es el año con más proyectos (4.799). Los países coordinadores con más proyectos son Reino
Unido (5.027), España (3.928) y Alemania (3.464).

### Vocabulario y ejemplos

![Palabras más frecuentes](resultados/graficas/Monica_palabras_frecuentes.png)

![Nube de palabras](resultados/graficas/Monica_nube_palabras.png)

Las palabras más frecuentes (*project*, *new*, *research*, *based*, *data*) son comunes a casi
todas las áreas, así que interesa una representación que pese más los términos específicos.

Un ejemplo de cada una de las cinco categorías más frecuentes (títulos recortados; el
cuaderno 01 muestra dos por categoría con su resumen):

| Categoría | `projectID` | Título |
| --- | ---: | --- |
| biological sciences | 836937 | *Personality in Community Ecology Responses: In…* |
| computer and information sciences | 780751 | *Big Data to Enable Global Disruption of the Gr…* |
| physical sciences | 751164 | *Geological constraints on the crustal structure…* |
| environmental engineering | 776714 | *Activating Circular Services in the Electric a…* |
| basic medicine | 710938 | *A breakthrough in Renal Cell Carcinoma: Person…* |

Varios ejemplos son interdisciplinares (la estructura de Marte aparece como ciencias físicas),
lo que ya anticipa el problema de quedarse con una sola etiqueta.

### Baseline

Predecir siempre la clase más frecuente (`DummyClassifier`, `most_frequent`) da en validación:

| Nivel | Accuracy | Macro-F1 |
| ---: | ---: | ---: |
| 2 | 0,108 | 0,005 |
| 1 | 0,392 | 0,094 |

Es el mínimo que tiene que superar cualquier modelo.

## 3. Metodología

### 3.1 Protocolo

- Todo lo que se aprende de los datos (vocabulario, IDF, Word2Vec, imputación, escalado y
  pesos de clase) se ajusta solo con entrenamiento.
- Hiperparámetros, épocas y mejoras se eligen por macro-F1 en validación.
- El test se usa una vez al final, sin reentrenar. Los modelos y matrices se registraron antes
  (`resultados/cierre_modelos_izan.json`).
- Todos los modelos se evalúan sobre los mismos proyectos y guardan sus predicciones por
  `projectID`, para poder compararlos de forma pareada.

Para la incertidumbre usamos bootstrap (1.000 remuestreos, semilla 42) para los intervalos del
95 %, y bootstrap pareado para comparar dos modelos: en cada remuestreo, los mismos proyectos
para los dos. Una diferencia solo cuenta si su intervalo no contiene el 0.

### 3.2 Preprocesamiento y representaciones

**TF-IDF.** Preprocesamiento con spaCy: minúsculas, tokenización, sin stopwords, sin números
ni tokens no alfabéticos o de dos caracteres o menos, y lematización. `max_features=10000`,
`min_df=5`, `max_df=0.90`, unigramas y bigramas. Matrices de 10.000 columnas.

**Word2Vec.** Entrenado con nuestro corpus, solo con los textos de entrenamiento: 300
dimensiones, ventana 5, `min_count=2`, skip-gram, 10 épocas, semilla 42 y un trabajador para
que sea repetible. Cada resumen es la media de los vectores de sus palabras conocidas; las
desconocidas se ignoran y, si no queda ninguna, se usa un vector de ceros.

| Conjunto | Tokens | Fuera de vocabulario | % | Documentos sin vector |
| --- | ---: | ---: | ---: | ---: |
| Entrenamiento | 2.998.584 | 30.423 | 1,01 | 0 |
| Validación | 1.503.614 | 41.061 | 2,73 | 1 |
| Test | 499.412 | 13.964 | 2,80 | 0 |

**BERT congelado.** `bert-base-uncased` como extractor, sin cambiar sus pesos y con el
`summary` sin preprocesar. Cada resumen es la media de los vectores de la última capa de sus
tokens reales (sin el relleno), 768 dimensiones. Usamos la media y no `[CLS]` porque, sin
fine-tuning, `[CLS]` no está entrenado para resumir el documento. Los textos de más de 512
tokens se truncan: la mediana es de 366 tokens y solo 28 resúmenes (0,09 %) pasan del límite,
así que no compensa partirlos en ventanas. La extracción tardó 16,5 minutos en una GPU T4.

TF-IDF no capta relaciones entre palabras; Word2Vec sí, pero al promediar pierde el orden y el
contexto; BERT congelado usa el contexto, pero no está adaptado a la tarea.

### 3.3 Clasificadores

- **Regresión logística** con las tres representaciones y la misma búsqueda: `C` en
  `[0.5, 2.0]`, con y sin `class_weight="balanced"` (`lbfgs`, 600 iteraciones). Word2Vec y
  BERT se estandarizan con entrenamiento. Se eligió porque es rápida con miles de columnas
  dispersas como las de TF-IDF y porque, al usar el mismo clasificador con las tres
  representaciones, las diferencias se deben solo a la representación.
- **Red propia (PyTorch) con Word2Vec:** una capa oculta ReLU con dropout. Se prueban 128
  neuronas, dropout 0,2 y tasa 0,001, y 256 neuronas, dropout 0,3 y tasa 0,0005, con Adam,
  lotes de 256 y entropía cruzada ponderada por clase. Hasta 30 épocas, parando tras cinco sin
  mejorar el macro-F1 de validación y recuperando la mejor. Es deliberadamente sencilla:
  Word2Vec ya da un vector de 300 dimensiones por resumen, y lo que se quiere comprobar es si
  un modelo no lineal mejora a la regresión logística con la misma entrada.

Se ajustan en los dos niveles. Búsquedas y configuraciones en `resultados/busqueda_*_izan.csv`
y `configuraciones_izan.json`.

### 3.4 Fine-tuning de BERT y SciBERT

Aquí se ajustan todos los pesos del Transformer con nuestras etiquetas:
`AutoModelForSequenceClassification` con el mismo `bert-base-uncased` y una capa lineal
encima. Al usar el mismo modelo base que en la versión congelada, la diferencia se debe solo a
adaptar los pesos.

Entrada sin preprocesar con `max_length=512`; AdamW, lote 16, 3 épocas, decaimiento 0,01,
calentamiento del 10 %, fp16 y semilla 42, en una GPU T4 de Colab o Kaggle (valores dentro de
los que recomiendan Devlin et al., 2019). Se evalúa en validación al final de cada época y se
conserva la de mejor macro-F1. Se probaron las tasas 2e-5 y 3e-5.

La primera versión dejaba 9 categorías pequeñas con F1 = 0. Para corregirlo se probaron,
eligiendo otra vez con validación:

- **Pesos de clase** en la pérdida: la raíz cuadrada de los pesos inversos a la frecuencia.
  Con los pesos inversos puros, la clase más pequeña (6 proyectos en entrenamiento) pesaría
  unas 350 veces más que la mayor; con la raíz, unas 19 veces (de 0,57 a 10,69).
- **SciBERT** (`allenai/scibert_scivocab_uncased`, Beltagy et al., 2019), la misma
  arquitectura preentrenada con artículos científicos.
- **4 épocas**, porque el macro-F1 seguía subiendo en la tercera.

## 4. Resultados en validación

Son los resultados con los que se eligió cada modelo. Como se usó la misma validación para
elegir, pueden ser algo optimistas; la estimación final es la de test.

### 4.1 Representaciones y clasificadores

| Clasificador | Representación | Accuracy n2 | Macro-F1 n2 | Accuracy n1 | Macro-F1 n1 |
| --- | --- | ---: | ---: | ---: | ---: |
| Regresión logística | TF-IDF | 0,491 | 0,395 | 0,665 | 0,626 |
| Regresión logística | Word2Vec | 0,444 | 0,293 | 0,637 | 0,575 |
| Regresión logística | BERT congelado | 0,408 | 0,269 | 0,636 | 0,575 |
| Red propia | Word2Vec | 0,407 | 0,314 | 0,617 | 0,577 |
| Clase mayoritaria | — | 0,108 | 0,005 | 0,392 | 0,094 |

![Búsqueda de la regresión logística en validación](resultados/graficas/izan_validacion_lr_n2.png)

Con TF-IDF y `C=2`, ponderar las clases baja la accuracy de 0,515 a 0,491 pero sube el
macro-F1 de 0,332 a 0,395. Como la métrica principal es macro-F1, se eligió la versión
ponderada.

![Curvas de la red con Word2Vec](resultados/graficas/izan_mlp_word2vec_n2_curvas.png)

En la red, la pérdida de validación se estanca y luego sube mientras la de entrenamiento sigue
bajando; por eso se conserva la mejor época de validación (15 en nivel 2 y 6 en nivel 1).

![Representaciones con el mismo clasificador, validación](resultados/graficas/izan_comparacion_representaciones_val.png)

### 4.2 Fine-tuning

| Nivel | Modelo | Pesos de clase | Tasa | Épocas | Mejor época | Accuracy | Macro-F1 | Minutos |
| ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 2 | BERT | No | 2e-5 | 3 | 3 | 0,573 | 0,338 | 29,5 |
| 2 | BERT | No | 3e-5 | 3 | 3 | 0,585 | 0,370 | 32,0 |
| 2 | BERT | Sí | 3e-5 | 4 | 4 | 0,585 | 0,460 | 35,7 |
| 2 | **SciBERT (elegido)** | Sí | 3e-5 | 4 | 4 | 0,588 | 0,479 | 34,1 |
| 1 | **BERT (elegido)** | No | 3e-5 | 3 | 3 | 0,715 | 0,676 | 34,3 |
| 1 | SciBERT | Sí | 3e-5 | 4 | 3 | 0,711 | 0,675 | 34,0 |

Cada decisión se comprobó con el bootstrap pareado:

- La tasa 3e-5 mejora a 2e-5 en +0,031 de macro-F1 (IC 95 %: 0,023 a 0,040).
- Los pesos de clase suben el macro-F1 en +0,091 (IC 95 %: 0,071 a 0,107) sin cambiar la
  accuracy (+0,000; IC 95 %: −0,007 a 0,007). No es efecto de la cuarta época: en la tercera,
  BERT con pesos ya tenía 0,453, frente a 0,370.
- SciBERT añade +0,018 de macro-F1 frente a BERT con pesos (IC 95 %: 0,002 a 0,034):
  significativo, pero pequeño.
- En total, +0,109 de macro-F1 (IC 95 %: 0,089 a 0,126) con la misma accuracy.
- En nivel 1, SciBERT con pesos empata con BERT (−0,001; IC 95 %: −0,013 a 0,010). Con 6
  clases no hay clases casi vacías que rescatar, así que nos quedamos con el modelo más simple.

![Curvas de SciBERT con pesos, nivel 2](resultados/graficas/finetuning_scibert_n2_lr3e-05_pesos_ep4_curvas.png)

El macro-F1 de validación sube en las cuatro épocas (0,349 → 0,432 → 0,466 → 0,479). La
pérdida de validación (ponderada) es mínima en la tercera y sube un poco en la cuarta (1,982 →
1,734 → 1,684 → 1,726): el modelo empieza a confiar demasiado en algunas predicciones, pero
sigue acertando más clases. Como elegimos por macro-F1, nos quedamos con la cuarta; más épocas seguramente ya
no compensarían.

![Curvas de BERT sin pesos, nivel 2](resultados/graficas/finetuning_bert_n2_lr3e-05_curvas.png)

![Curvas de BERT, nivel 1](resultados/graficas/finetuning_bert_n1_lr3e-05_curvas.png)

Sin pesos, la pérdida de validación bajaba en las tres épocas. En nivel 1 sube algo en la
tercera (0,809 → 0,762 → 0,796), pero el macro-F1 sigue mejorando y se conserva esa época.

![F1 por clase de BERT sin pesos, validación](resultados/graficas/f1_por_clase_finetuning_bert_n2_lr3e-05_val.png)

![F1 por clase del modelo elegido, validación](resultados/graficas/f1_por_clase_finetuning_scibert_n2_lr3e-05_pesos_ep4_val.png)

Comparando las dos figuras (BERT sin pesos arriba, SciBERT con pesos abajo), las categorías
con F1 = 0 pasan de 9 a 1 (*other medical sciences*, con 2
proyectos en validación). Las otras 8 (ingeniería química, ingeniería médica, biotecnología
industrial, ciencias veterinarias…) pasan a tener F1 entre 0,14 y 0,59, y las categorías
grandes (500 proyectos o más) pierden como mucho 0,021. Por eso sube el macro-F1 sin que baje
la accuracy.

## 5. Evaluación final en test

Con todo decidido, cada modelo elegido se evaluó una sola vez sobre los mismos 3.199 proyectos
de test. El fine-tuning es SciBERT con pesos en nivel 2 y BERT en nivel 1. Antes de evaluarlo,
comprobamos que el modelo cargado repetía el 100 % de sus predicciones guardadas en 300
proyectos de validación.

| Modelo | Accuracy n2 | Macro-F1 n2 | Accuracy n1 | Macro-F1 n1 |
| --- | ---: | ---: | ---: | ---: |
| **Fine-tuning** | **0,599** (0,583–0,616) | **0,479** (0,446–0,503) | **0,715** (0,700–0,730) | **0,644** (0,618–0,666) |
| TF-IDF + reg. logística | 0,491 (0,474–0,509) | 0,399 (0,367–0,425) | 0,659 (0,642–0,675) | 0,607 (0,585–0,630) |
| Word2Vec + reg. logística | 0,444 (0,425–0,460) | 0,291 (0,267–0,310) | 0,649 (0,632–0,664) | 0,581 (0,553–0,608) |
| BERT congelado + reg. logística | 0,399 (0,382–0,416) | 0,266 (0,243–0,285) | 0,623 (0,606–0,639) | 0,556 (0,532–0,581) |
| Word2Vec + red propia | 0,403 (0,386–0,419) | 0,309 (0,287–0,326) | 0,616 (0,600–0,632) | 0,571 (0,551–0,592) |
| TF-IDF + metadatos (extensión) | 0,489 (0,471–0,505) | 0,379 (0,348–0,402) | — | — |
| Solo metadatos (extensión) | 0,132 (0,121–0,144) | 0,026 (0,023–0,029) | — | — |
| Clase mayoritaria | 0,108 (0,098–0,119) | 0,005 (0,005–0,005) | 0,392 (0,374–0,409) | 0,094 (0,091–0,097) |

Entre paréntesis, el intervalo del 95 % con bootstrap.

![Representaciones con el mismo clasificador, test](resultados/graficas/izan_comparacion_representaciones_test.png)

### 5.1 Qué diferencia es significativa

Con 3.199 proyectos, el intervalo del 95 % de una diferencia pareada tiene un margen típico de
±1,6 puntos de accuracy y ±2,6 de macro-F1 (hasta ±3,4). Por debajo de 2–3 puntos de macro-F1
no se puede distinguir una diferencia del azar, así que solo interpretamos las marcadas como
significativas.

| Comparación (A − B) | Nivel | Δ accuracy (IC 95 %) | ¿Sig.? | Δ macro-F1 (IC 95 %) | ¿Sig.? |
| --- | ---: | --- | :---: | --- | :---: |
| Fine-tuning − TF-IDF | 2 | +0,108 (0,089 a 0,127) | Sí | +0,080 (0,048 a 0,112) | Sí |
| Fine-tuning − TF-IDF | 1 | +0,056 (0,039 a 0,072) | Sí | +0,036 (0,012 a 0,057) | Sí |
| Fine-tuning − BERT congelado | 2 | +0,200 (0,182 a 0,220) | Sí | +0,213 (0,178 a 0,245) | Sí |
| Fine-tuning − BERT congelado | 1 | +0,093 (0,074 a 0,109) | Sí | +0,087 (0,061 a 0,113) | Sí |
| TF-IDF − BERT congelado | 2 | +0,093 (0,076 a 0,111) | Sí | +0,133 (0,097 a 0,166) | Sí |
| TF-IDF − BERT congelado | 1 | +0,036 (0,020 a 0,053) | Sí | +0,051 (0,026 a 0,077) | Sí |
| TF-IDF − Word2Vec | 2 | +0,048 (0,032 a 0,065) | Sí | +0,108 (0,075 a 0,136) | Sí |
| TF-IDF − Word2Vec | 1 | +0,010 (−0,004 a 0,025) | No | +0,026 (−0,000 a 0,051) | No |
| Word2Vec − BERT congelado | 2 | +0,045 (0,028 a 0,062) | Sí | +0,025 (0,001 a 0,050) | Sí |
| Word2Vec − BERT congelado | 1 | +0,026 (0,010 a 0,040) | Sí | +0,025 (−0,001 a 0,052) | No |
| Red − reg. logística (Word2Vec) | 2 | −0,041 (−0,057 a −0,025) | Sí | +0,018 (−0,006 a 0,041) | No |
| Red − reg. logística (Word2Vec) | 1 | −0,033 (−0,047 a −0,019) | Sí | −0,010 (−0,034 a 0,015) | No |
| TF-IDF + metadatos − TF-IDF | 2 | −0,002 (−0,011 a 0,006) | No | −0,020 (−0,042 a −0,002) | Sí |

Las representaciones se comparan con regresión logística. Son intervalos sobre un único
reparto, sin corregir por comparaciones múltiples, y no recogen la variabilidad de reentrenar.

### 5.2 Discusión

**Representaciones.** Con el mismo clasificador, el orden es TF-IDF, Word2Vec y BERT congelado
en los dos niveles. En nivel 2 todas las diferencias son significativas; en nivel 1 se
acortan y, en macro-F1, solo se mantiene la de TF-IDF frente a BERT congelado. Es decir, el
ranking no cambia con la granularidad: con 6 clases las representaciones se parecen más, pero
ninguna adelanta a otra. Que BERT congelado quede último tiene sentido: al promediar un BERT
no adaptado se mezcla información general del lenguaje, mientras que TF-IDF conserva los
términos técnicos que distinguen cada área.

**Fine-tuning.** Es el mejor modelo en las dos métricas y en los dos niveles. El mismo BERT
pasa de ser la peor representación a ser el mejor modelo al adaptarlo: +0,213 de macro-F1 en
nivel 2 frente a la versión congelada. Frente a TF-IDF gana +0,080 en nivel 2 y +0,036 en
nivel 1. En nivel 2 esto solo se consiguió con los pesos de clase: sin ellos ganaba en
accuracy pero perdía en macro-F1 (−0,026 en validación).

**Red propia.** Pierde accuracy y empata en macro-F1 con la regresión logística: no aporta una
mejora clara. Su pérdida ponderada favorece las clases pequeñas a costa de las grandes.

**Validación frente a test.** En nivel 2 el macro-F1 del fine-tuning es 0,479 en los dos. En
nivel 1 baja de 0,676 a 0,644, sobre todo por la raíz más pequeña, *agricultural sciences* (64
proyectos en test, F1 0,32). Es el optimismo normal de elegir con validación más el ruido del
muestreo, y no cambia ninguna conclusión.

### 5.3 Análisis de errores

| | Fine-tuning n2 | TF-IDF n2 | Fine-tuning n1 | TF-IDF n1 |
| --- | ---: | ---: | ---: | ---: |
| Errores | 1.283 | 1.627 | 911 | 1.091 |
| Clases con F1 = 0 | 3 | 2 | 0 | 0 |
| % de errores que son otra categoría válida del proyecto | 51,8 | 50,1 | 60,7 | 60,0 |
| Accuracy | 0,599 | 0,491 | 0,715 | 0,659 |
| Accuracy contando cualquier categoría válida | 0,807 | 0,746 | 0,888 | 0,864 |
| % de errores en una categoría hermana | 35,7 | 34,7 | — | — |
| % esperado si el error fuese al azar | 20,9 | 20,0 | — | — |

![F1 por clase del modelo elegido, test](resultados/graficas/f1_por_clase_finetuning_scibert_n2_lr3e-05_pesos_ep4_test.png)

![Matriz de confusión del mejor modelo, test, nivel 2](resultados/graficas/confusion_finetuning_scibert_n2_lr3e-05_pesos_ep4_test.png)

![Matriz de confusión, test, nivel 1](resultados/graficas/confusion_finetuning_bert_n1_lr3e-05_test.png)

![F1 por clase, test, nivel 1](resultados/graficas/f1_por_clase_finetuning_bert_n1_lr3e-05_test.png)

Algo más de la mitad de los errores de nivel 2 (y el 61 % en nivel 1) son otra categoría que
el proyecto también tiene, pero que descartamos al quedarnos con la primera. Si contaran como
acierto, la accuracy del fine-tuning pasaría de 0,599 a 0,807 en nivel 2 y de 0,715 a 0,888 en
nivel 1. Este es el techo del que habla el enunciado.

Los errores tampoco son aleatorios: el 35,7 % cae en una categoría hermana (misma raíz de nivel
1), frente al 20,9 % esperable por azar. Las confusiones más frecuentes son entre ciencias
biológicas, medicina básica y medicina clínica, y de ingeniería eléctrica hacia informática,
que tienen raíces distintas en EuroSciVoc pero temas muy cercanos. En nivel 1, entre ciencias
naturales, ingeniería y medicina.

TF-IDF falla de la misma forma, aunque con 344 errores más en nivel 2. Las tres categorías con
F1 = 0 del fine-tuning tienen 1 o 3 proyectos en test, demasiado pocos para medir su F1.

Más detalle en `resultados/resumen_errores_test.csv`, `por_clase_*_test.csv` y
`errores_*_test.csv`. Las matrices de confusión de TF-IDF están en
`resultados/graficas/izan_confusion_elegido_n{1,2}_test.png`.

## 6. Extensión

### 6.1 ¿Qué aporta el texto?

Seguimos la primera propuesta del enunciado: tres regresiones logísticas con los mismos
proyectos y la misma búsqueda, una solo con el texto (TF-IDF), otra solo con metadatos y otra
con los dos concatenados.

Los metadatos son el logaritmo del coste y de la contribución europea, la duración en días, el
número de países y el país coordinador. Los ausentes se imputan con la mediana de
entrenamiento, las variables numéricas se estandarizan y el país va en one-hot. No se usa nada
que contenga la etiqueta.

| Entrada (nivel 2) | Accuracy val | Macro-F1 val | Accuracy test | Macro-F1 test |
| --- | ---: | ---: | ---: | ---: |
| Solo texto (TF-IDF) | 0,491 | 0,395 | 0,491 | 0,399 |
| Solo metadatos | 0,135 | 0,025 | 0,132 | 0,026 |
| Texto + metadatos | 0,486 | 0,373 | 0,489 | 0,379 |
| Clase mayoritaria | 0,108 | 0,005 | 0,108 | 0,005 |

![Texto y metadatos, test](resultados/graficas/izan_extension_test.png)

Sin los resúmenes se consigue muy poco: en test, los metadatos solos recuperan alrededor del
5 % de la mejora en macro-F1 que logra el texto sobre la clase mayoritaria, y un 6 % de la de
accuracy. El coste, la duración o el país dicen poco del área científica, porque proyectos de
áreas muy distintas pueden tener tamaños y países parecidos. Al añadirlos al texto, el
macro-F1 baja ligeramente (−0,020, significativo por poco) y la accuracy no cambia: lo más
probable es que solo añadan ruido. Es un resultado negativo, pero responde a la pregunta: casi
todo lo que aprende el modelo sale del resumen.

### 6.2 BERT frente a SciBERT

El enunciado también propone comparar Transformer generales y del dominio. Con la misma
configuración y los mismos pesos de clase, SciBERT mejora a BERT en +0,018 de macro-F1 en nivel
2 (validación) y empata en nivel 1. Ayuda algo, pero mucho menos que adaptar el modelo o
ponderar las clases.

## 7. Conclusiones y limitaciones

- El mejor modelo acierta el 60 % en nivel 2 y el 72 % en nivel 1, frente al 11 % y el 39 % de
  la clase mayoritaria. Pero hay un techo: la mitad de los errores son otra categoría válida
  del proyecto y, contándolas, la accuracy sería del 81 % y el 89 %.
- Con el mismo clasificador, TF-IDF es la mejor representación, seguida de Word2Vec y BERT
  congelado, y el orden no cambia entre niveles.
- Adaptar BERT con fine-tuning es lo que más mejora y da el mejor modelo, con diferencias
  significativas frente a TF-IDF. La red propia no mejora a la regresión logística.
- El desbalance es la principal dificultad. Ponderar las clases fue clave: en el fine-tuning
  subió el macro-F1 en +0,091 sin perder accuracy.
- Los metadatos casi no aportan, y SciBERT mejora poco a BERT.
- Limitaciones: búsquedas de hiperparámetros pequeñas por el coste de GPU; un solo reparto y
  una sola semilla; clases con muy pocos proyectos, cuyo F1 no es fiable; y etiquetas en parte
  generadas automáticamente a partir del mismo texto. Una continuación natural sería tratarlo
  como un problema multietiqueta.

## 8. Reproducción

```powershell
python -m pip install -r requirements.txt
python -m spacy download en_core_web_sm
python -m jupyter lab
```

Los dos Excel del enunciado van en `datos/` y no se suben a GitHub. Los cuadernos se ejecutan
en orden:

1. `01_datos_y_representaciones.ipynb`. Se ejecutó en Google Colab; las celdas de subir y
   descargar archivos solo sirven allí.
2. `02_modelos_y_extension.ipynb`. Está guardado en modo final (`EVALUAR_TEST=True`,
   `SOLO_MODELOS_ELEGIDOS=True`); para reentrenar desde cero, poner los dos a `False`.
3. `03_bert_y_comparacion.ipynb`. Lo que necesita GPU está desactivado con interruptores:
   `GENERAR_TODO` (BERT congelado, 16,5 min en una T4), `ENTRENAR_FT` y
   `EJECUTAR_PLAN_MEJORAS` (unos 30–35 min por modelo). La evaluación en test solo predice y
   funciona en CPU.

Los resultados ya están en `resultados/`, así que no hace falta reentrenar para revisar el
análisis. Las matrices de vectores y los pesos de los modelos (unos 440 MB cada uno) no se
suben por su tamaño. Las versiones de las bibliotecas están en `resultados/entorno_izan.json` y
en `resultados/finetuning_busqueda_nivel*.csv`.

## 9. Contribuciones

- **Mónica:** cuaderno inicial (preparación de datos, primer extractor BERT y primera regresión
  logística) y cuaderno 01: etiquetas, análisis exploratorio, preprocesamiento, TF-IDF y
  Word2Vec.
- **Izan:** `funciones.py` y cuaderno 02: regresión logística, red propia, extensión con
  metadatos y evaluación de estos modelos en test.
- **Sara:** cuaderno 03: BERT congelado, fine-tuning de BERT y SciBERT, evaluación en test,
  comparación conjunta con bootstrap pareado y análisis de errores; integración del informe.

## 10. Fuentes y uso de IA

- Enunciado del proyecto y datos H2020 y EuroSciVoc proporcionados por la asignatura.
- Devlin, J., Chang, M.-W., Lee, K. y Toutanova, K. (2019). *BERT: Pre-training of Deep
  Bidirectional Transformers for Language Understanding*. NAACL-HLT.
- Beltagy, I., Lo, K. y Cohan, A. (2019). *SciBERT: A Pretrained Language Model for Scientific
  Text*. EMNLP-IJCNLP.
- Bibliotecas: Hugging Face Transformers, scikit-learn, PyTorch, Gensim, spaCy y wordcloud.
- GPU de Google Colab y Kaggle.

Uso de IA (todos los resultados y figuras proceden de ejecuciones reales):

- **Mónica** utilizó ChatGPT como apoyo para identificar y solucionar errores de programación.
- **Izan** utilizó ChatGPT como ayuda para completar y revisar el código y la documentación de
  su parte.
- **Sara** utilizó Claude (Anthropic) como apoyo para identificar y solucionar errores de
  programación y para la documentación.
