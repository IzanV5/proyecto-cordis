# Resultados

Los tres cuadernos usan `particiones.csv`: 19.189 proyectos de entrenamiento, 9.594 de
validación y 3.199 de test, con semilla 42 y estratificación por la etiqueta de nivel 2. Las
métricas usan la primera etiqueta válida de cada proyecto. Todas las predicciones siguen el
esquema `projectID,nivel,conjunto,y_real,y_pred`, lo que permite compararlas por proyecto.

Los sufijos `_val` y `_test` indican el conjunto: `_val` es con lo que se tomaron las
decisiones y `_test`, la evaluación final, hecha una sola vez.

## Datos y representaciones (cuaderno 01)

- `Monica_word2vec_oov.csv`: palabras fuera del vocabulario de Word2Vec y documentos sin
  vector en cada conjunto.
- `graficas/Monica_*.png` y `graficas/proyectos_por_anio_monica.png`: figuras del análisis
  exploratorio.

## Clasificadores y extensión (cuaderno 02)

- `metricas_izan.csv`: diez configuraciones elegidas, en validación y en test.
- `predicciones/izan_*_{val,test}.csv`: predicciones por proyecto.
- `izan_por_clase_*`: precisión, recall, F1 y soporte por clase.
- `busqueda_lr_izan.csv`, `busqueda_red_izan.csv` e `izan_mlp_*_historial.csv`: búsquedas de
  hiperparámetros y curvas de la red en validación.
- `configuraciones_izan.json` y `representaciones_izan_config.json`: parámetros elegidos.
- `entorno_izan.json`: versiones de las bibliotecas utilizadas.
- `ranking_representaciones_izan_{val,test}.csv` y `extension_izan_{val,test}.csv`:
  comparación de representaciones con el mismo clasificador y extensión con metadatos.
- `intervalos_izan_test.csv`, `diferencias_izan_test.csv`, `resumen_errores_izan_test.csv` e
  `izan_errores_*_test.csv`: intervalos, diferencias pareadas y errores de sus modelos en test.
- `cierre_modelos_izan.json`, `procedencia_representaciones_izan.json` y
  `comprobaciones_izan.json`: registro de modelos, matrices y particiones antes de evaluar
  test, origen de las representaciones y comprobaciones de coherencia de las métricas.
- `izan_word2vec_oov.csv`: misma tabla de palabras fuera de vocabulario, regenerada al
  reconstruir las representaciones.
- `graficas/izan_*`: búsqueda, curvas, comparación de representaciones, extensión y matrices
  de confusión.

## BERT, fine-tuning y comparación conjunta (cuaderno 03)

- `bert_congelado_config.json`: configuración y duración de la extracción de BERT congelado.
- `metricas_sara.csv`: todos los fine-tuning probados en validación y los dos elegidos en test.
- `finetuning_busqueda_nivel{1,2}.csv`: configuraciones probadas, mejor época, duración y
  versiones de `torch` y `transformers`; `finetuning_*_historial.json`, historial por época;
  `finetuning_mapeo_nivel{1,2}.json`, correspondencia entre índices y códigos EuroSciVoc.
- `predicciones/finetuning_*` y `predicciones/baseline_mayoritaria_*`: predicciones por proyecto.
- Comparación conjunta de todos los modelos: `metricas.csv`, `intervalos_{val,test}.csv`
  (bootstrap con 1.000 remuestreos, semilla 42), `diferencias_{val,test}.csv` (bootstrap
  pareado por `projectID`; significativa si el IC 95 % no contiene el 0),
  `ranking_representaciones_{val,test}.csv`, `resumen_errores_{val,test}.csv`, `por_clase_*`
  y `errores_*` (con la marca de si la predicción es otra categoría válida del proyecto).
- `graficas/`: curvas del fine-tuning, F1 por clase y matrices de confusión.

## Lo que no está en GitHub

Por su tamaño, las matrices de vectores (`datos/cache/`) y los pesos de los modelos ajustados
(unos 440 MB cada uno) no se suben. No hacen falta para leer los resultados ni para repetir la
comparación, que solo usa las predicciones guardadas aquí.
