# Datos

Los dos Excel del enunciado van en esta carpeta y no se suben a GitHub:

- `projects.xlsx`
- `SciVocCodes.xlsx`

`cache/` se crea al guardar los vectores y tampoco se sube. TF-IDF y Word2Vec se generan con
el cuaderno 01 y BERT congelado con el cuaderno 03. Una caché compartida debe proceder del
mismo reparto y de los mismos datos: las funciones comprueban que el contenido y el orden
coinciden.

Si se cambia el preprocesamiento o los parámetros de una representación, hay que volver a
generar sus vectores antes de comparar resultados.
