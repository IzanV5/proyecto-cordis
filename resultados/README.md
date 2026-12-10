# Resultados

Los tres cuadernos usan la misma partición (particiones.csv): 19.189 proyectos de entrenamiento,
9.594 de validación y 3.199 de test, semilla 42 y estratificación de nivel 2.
Las predicciones usan projectID,nivel,conjunto,y_real,y_pred.

- metricas.csv: tabla conjunta generada por el cuaderno 03; metricas_clasicos.csv y
  metricas_transformers.csv contienen los resultados por tipo de modelo.
- predicciones/: predicciones individuales de validación y test, incluida la clase mayoritaria.
- word2vec_oov.csv: cobertura del vocabulario y documentos sin vector.
- busqueda_lr.csv, busqueda_red.csv, mlp_*_historial.csv: búsquedas y curvas de clasificadores.
- configuraciones_clasicos.json, representaciones_config.json, entorno_clasicos.json:
  parámetros y versiones de los experimentos clásicos.
- cierre_modelos_clasicos.json, procedencia_representaciones.json, comprobaciones_clasicos.json:
  registro del cierre, las huellas y las comprobaciones de coherencia.
- bert_congelado_config.json: configuración y medición de la extracción de BERT.
- finetuning_busqueda_nivel*.csv, finetuning_*_historial.json, finetuning_mapeo_nivel*.json:
  búsqueda, curvas y mapeo de etiquetas de Transformers.
- intervalos_{val,test}.csv y diferencias_{val,test}.csv: bootstrap conjunto por proyecto.
- ranking_representaciones_{val,test}.csv, extension_{val,test}.csv: comparación y extensión.
- por_clase_* y errores_*: desglose y diagnóstico de errores; resumen_errores_{val,test}.csv
  reúne los diagnósticos de los modelos elegidos.
- graficas/: figuras del EDA, curvas, comparación y errores.

Las tablas conjuntas se generan exclusivamente desde las predicciones y CSV fuente, sin reutilizar
la tabla conjunta de una ejecución anterior. Las matrices y pesos no se suben por su tamaño.
La reproducción independiente escribe en otras carpetas; consultar el README principal.
