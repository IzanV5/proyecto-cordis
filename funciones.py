"""Funciones compartidas por los tres cuadernos del proyecto CORDIS.

Cada cuaderno usa las mismas particiones y el mismo formato de resultados.
"""

import ast
import hashlib
import os
from pathlib import Path

import numpy as np
import pandas as pd


RAIZ = Path(__file__).resolve().parent
DATOS = RAIZ / "datos"
# Una reproducción independiente conserva los resultados y pesos de la entrega.
REPRODUCCION = os.environ.get("CORDIS_REPRODUCCION") == "1"
CACHE = DATOS / "cache" / "reproduccion" if REPRODUCCION else DATOS / "cache"
RESULTADOS = RAIZ / ("resultados_reproduccion" if REPRODUCCION else "resultados")
FIGURAS = RESULTADOS / "graficas"
PARTICIONES = RAIZ / "resultados" / "particiones.csv"
MODELOS_TRANSFORMERS = RAIZ / "modelos" / "reproduccion" if REPRODUCCION else RAIZ / "modelos"
SEMILLA = 42
NOMBRES_CONJUNTOS = ("train", "val", "test")


def cargar_datos(carpeta=DATOS):
    """Lee los dos Excel desde la carpeta local indicada."""
    carpeta = Path(carpeta)
    rutas = [carpeta / "projects.xlsx", carpeta / "SciVocCodes.xlsx"]
    ausentes = [ruta.name for ruta in rutas if not ruta.is_file()]
    if ausentes:
        raise FileNotFoundError(
            f"Faltan {', '.join(ausentes)} en {carpeta}. "
            "Copia ahí los Excel proporcionados por el profesor."
        )
    return tuple(pd.read_excel(ruta) for ruta in rutas)


def convertir_codigos(valor):
    """Convierte las listas de códigos guardadas como texto en el Excel."""
    if isinstance(valor, (list, tuple)):
        return list(valor)
    if pd.isna(valor):
        return []
    if isinstance(valor, str):
        resultado = ast.literal_eval(valor)
        if isinstance(resultado, (list, tuple)):
            return list(resultado)
    raise ValueError(f"Lista EuroSciVoc con formato inesperado: {valor!r}")


def preparar_datos(projects, scivoc):
    """Asigna la primera etiqueta válida de nivel 2 y su raíz de nivel 1.

    Mantiene la regla del cuaderno original. Las fechas ausentes se conservan:
    si se usan en un modelo, la imputación debe ajustarse con entrenamiento.
    """
    catalogo = scivoc.dropna(subset=["code"]).copy()
    jerarquias = {
        int(fila.code): [int(x) for x in str(fila.full_code).split("/") if x]
        for fila in catalogo.itertuples()
    }
    nombres = dict(zip(catalogo["code"].astype(int), catalogo["title"]))

    df = projects.dropna(subset=["euroSciVocCode"]).copy()
    df["euroSciVocCode"] = df["euroSciVocCode"].map(convertir_codigos)

    def etiquetas(codigos):
        for codigo in codigos:
            niveles = jerarquias.get(int(codigo), [])
            if len(niveles) >= 2:
                return niveles[0], niveles[1]
        return np.nan, np.nan

    etiquetas_proyecto = df["euroSciVocCode"].map(etiquetas)
    df["label_nivel1"] = etiquetas_proyecto.map(lambda par: par[0])
    df["label_nivel2"] = etiquetas_proyecto.map(lambda par: par[1])
    df = df.dropna(subset=["label_nivel2"]).copy()
    df[["label_nivel1", "label_nivel2"]] = df[
        ["label_nivel1", "label_nivel2"]
    ].astype(int)
    df["categoria_nivel2"] = df["label_nivel2"].map(nombres)
    df["summary"] = df["summary"].fillna("").astype(str)

    for columna in ("startDate", "endDate"):
        df[columna] = pd.to_datetime(df[columna], errors="coerce")
    for columna in ("publicationID", "patentID"):
        df[columna] = df[columna].fillna("[]")

    if df["projectID"].duplicated().any():
        raise ValueError("Hay projectID repetidos; revisadlos antes de dividir los datos.")
    return df.reset_index(drop=True)


def indices_particiones(etiquetas, semilla=SEMILLA):
    """Devuelve índices estratificados: 60 % train, 30 % val y 10 % test."""
    from sklearn.model_selection import train_test_split

    etiquetas = np.asarray(etiquetas)
    indices = np.arange(len(etiquetas))
    train, temporal = train_test_split(
        indices, test_size=0.40, random_state=semilla, stratify=etiquetas
    )
    val, test = train_test_split(
        temporal,
        test_size=0.25,
        random_state=semilla,
        stratify=etiquetas[temporal],
    )
    return dict(zip(NOMBRES_CONJUNTOS, (train, val, test)))


def cargar_o_crear_particiones(df, ruta=PARTICIONES):
    """Reutiliza el reparto guardado y comprueba que IDs y etiquetas coinciden.

    El orden se guarda para que las matrices de los cuadernos correspondan
    siempre a los mismos proyectos. Si cambian las etiquetas, hay que revisar
    el reparto entre todos antes de sustituir el CSV.
    """
    ruta = Path(ruta)
    columnas = ["projectID", "label_nivel1", "label_nivel2"]
    if df.empty or df["projectID"].duplicated().any():
        raise ValueError("Se necesitan proyectos válidos con identificadores únicos.")

    if not ruta.exists():
        partes = []
        for nombre, indices in indices_particiones(df["label_nivel2"]).items():
            parte = df.iloc[indices][columnas].copy()
            parte["conjunto"] = nombre
            parte["orden"] = np.arange(len(parte))
            partes.append(parte)
        reparto = pd.concat(partes, ignore_index=True)
        ruta.parent.mkdir(parents=True, exist_ok=True)
        reparto.to_csv(ruta, index=False)
    else:
        reparto = pd.read_csv(ruta)

    requeridas = set(columnas + ["conjunto", "orden"])
    if not requeridas.issubset(reparto.columns):
        raise ValueError("El CSV de particiones no tiene las columnas necesarias.")
    if reparto["projectID"].duplicated().any():
        raise ValueError("Hay proyectos repetidos en las particiones guardadas.")
    if set(reparto["projectID"]) != set(df["projectID"]):
        raise ValueError("Han cambiado los proyectos. Revisad el CSV de particiones.")
    if set(reparto["conjunto"]) != set(NOMBRES_CONJUNTOS):
        raise ValueError("Las particiones deben contener train, val y test.")

    actual = df.set_index("projectID")
    guardado = reparto.set_index("projectID")
    for columna in ("label_nivel1", "label_nivel2"):
        if not np.array_equal(
            actual.loc[guardado.index, columna].to_numpy(),
            guardado[columna].to_numpy(),
        ):
            raise ValueError("Han cambiado las etiquetas. Revisad las particiones.")

    conjuntos = {}
    for nombre in NOMBRES_CONJUNTOS:
        parte = reparto[reparto["conjunto"] == nombre].sort_values("orden")
        if not np.array_equal(parte["orden"].to_numpy(), np.arange(len(parte))):
            raise ValueError(f"El orden de la partición {nombre} no es válido.")
        conjuntos[nombre] = actual.loc[parte["projectID"]].reset_index()
    return conjuntos


def preprocesar_resumenes(textos, nlp=None):
    """Lematiza, pasa a minúsculas y elimina stopwords y tokens cortos."""
    if nlp is None:
        import spacy

        try:
            nlp = spacy.load("en_core_web_sm", disable=["parser", "ner"])
        except OSError as error:
            raise OSError(
                "Falta el modelo de inglés. Ejecuta: "
                "python -m spacy download en_core_web_sm"
            ) from error
    return [
        " ".join(
            token.lemma_.lower()
            for token in doc
            if token.is_alpha and not token.is_stop and len(token.text) > 2
        )
        for doc in nlp.pipe(textos, batch_size=256)
    ]


def crear_tfidf(documentos, **parametros):
    """Aprende el vocabulario con train y transforma val y test."""
    from sklearn.feature_extraction.text import TfidfVectorizer

    opciones = dict(max_features=10000, min_df=5, max_df=0.90, ngram_range=(1, 2))
    opciones.update(parametros)
    modelo = TfidfVectorizer(**opciones)
    matrices = {"train": modelo.fit_transform(documentos["train"])}
    for nombre in ("val", "test"):
        matrices[nombre] = modelo.transform(documentos[nombre])
    return modelo, matrices


def obtener_embedding_documento(tokens, modelo):
    """Promedia palabras conocidas; usa ceros si no hay ninguna."""
    vectores = [modelo.wv[palabra] for palabra in tokens if palabra in modelo.wv]
    if not vectores:
        return np.zeros(modelo.vector_size, dtype=np.float32)
    return np.mean(vectores, axis=0).astype(np.float32)


def crear_word2vec(documentos, **parametros):
    """Entrena Word2Vec solo con train y calcula la media por documento."""
    from gensim.models import Word2Vec

    tokens = {nombre: [doc.split() for doc in docs] for nombre, docs in documentos.items()}
    opciones = dict(
        vector_size=300, window=5, min_count=2, workers=1, sg=1, epochs=10, seed=SEMILLA
    )
    opciones.update(parametros)
    modelo = Word2Vec(sentences=tokens["train"], **opciones)
    matrices = {
        nombre: np.vstack([obtener_embedding_documento(doc, modelo) for doc in docs])
        for nombre, docs in tokens.items()
    }
    resumen = []
    for nombre, docs in tokens.items():
        total = sum(len(doc) for doc in docs)
        desconocidas = sum(palabra not in modelo.wv for doc in docs for palabra in doc)
        vacios = sum(not any(palabra in modelo.wv for palabra in doc) for doc in docs)
        resumen.append(
            dict(
                conjunto=nombre,
                tokens=total,
                tokens_oov=desconocidas,
                porcentaje_oov=100 * desconocidas / total if total else 0,
                documentos_sin_vector=vacios,
            )
        )
    return modelo, matrices, pd.DataFrame(resumen)


def _huella(df):
    columnas = ["projectID", "summary", "label_nivel1", "label_nivel2"]
    contenido = df[columnas].to_csv(index=False, lineterminator="\n")
    return hashlib.sha256(contenido.encode("utf-8")).hexdigest()


def guardar_representacion(nombre, matrices, conjuntos):
    """Guarda vectores locales junto a la huella de los proyectos y su orden."""
    import joblib

    if set(matrices) != set(NOMBRES_CONJUNTOS):
        raise ValueError("Hay que guardar matrices de train, val y test.")
    for parte in NOMBRES_CONJUNTOS:
        if matrices[parte].shape[0] != len(conjuntos[parte]):
            raise ValueError(f"La matriz de {parte} no coincide con sus proyectos.")
    CACHE.mkdir(parents=True, exist_ok=True)
    ruta = CACHE / f"{nombre}.joblib"
    joblib.dump(
        dict(matrices=matrices, huellas={k: _huella(conjuntos[k]) for k in NOMBRES_CONJUNTOS}),
        ruta,
        compress=3,
    )
    return ruta


def cargar_representacion(nombre, conjuntos):
    """Carga vectores y detecta cambios de datos o del orden de los proyectos."""
    import joblib

    ruta = CACHE / f"{nombre}.joblib"
    if not ruta.exists():
        cuaderno = "03_bert_y_comparacion.ipynb" if nombre == "bert" else "01_datos_y_representaciones.ipynb"
        raise FileNotFoundError(f"Falta {ruta.name}. Genera los vectores en {cuaderno}.")
    contenido = joblib.load(ruta)
    for parte in NOMBRES_CONJUNTOS:
        if contenido["huellas"][parte] != _huella(conjuntos[parte]):
            raise ValueError(f"Los vectores {nombre} ya no corresponden a los datos. Genéralos de nuevo.")
        if contenido["matrices"][parte].shape[0] != len(conjuntos[parte]):
            raise ValueError(f"El número de vectores {nombre} de {parte} es incorrecto.")
    return contenido["matrices"]


def evaluar(y_real, y_predicha, clases=None):
    """Calcula las dos métricas principales con las mismas clases de referencia."""
    from sklearn.metrics import accuracy_score, f1_score

    return dict(
        accuracy=float(accuracy_score(y_real, y_predicha)),
        macro_f1=float(
            f1_score(y_real, y_predicha, labels=clases, average="macro", zero_division=0)
        ),
    )


def guardar_metricas(
    experimento, representacion, modelo, nivel, conjunto, metricas,
    archivo="metricas.csv",
):
    """Añade o actualiza un resultado en el CSV del tipo de modelo indicado."""
    RESULTADOS.mkdir(parents=True, exist_ok=True)
    ruta = RESULTADOS / archivo
    ruta.parent.mkdir(parents=True, exist_ok=True)
    fila = dict(
        experimento=experimento,
        representacion=representacion,
        modelo=modelo,
        nivel=nivel,
        conjunto=conjunto,
        **metricas,
    )
    if ruta.exists():
        tabla = pd.read_csv(ruta)
        misma = (
            (tabla["experimento"] == experimento)
            & (tabla["nivel"] == nivel)
            & (tabla["conjunto"] == conjunto)
        )
        tabla = tabla.loc[~misma]
        tabla = pd.concat([tabla, pd.DataFrame([fila])], ignore_index=True)
    else:
        tabla = pd.DataFrame([fila])
    tabla.to_csv(ruta, index=False)
    return tabla


def guardar_predicciones(experimento, nivel, conjunto, conjuntos, y_predicha):
    """Guarda una predicción por proyecto con los códigos EuroSciVoc originales."""
    if nivel not in (1, 2) or conjunto not in NOMBRES_CONJUNTOS:
        raise ValueError("El nivel o el conjunto indicado no es válido.")
    parte = conjuntos[conjunto]
    predicciones = np.asarray(y_predicha)
    if predicciones.ndim != 1 or len(predicciones) != len(parte):
        raise ValueError("Debe haber una predicción por proyecto del conjunto.")
    columna = f"label_nivel{nivel}"
    clases = set(conjuntos["train"][columna])
    if not set(predicciones).issubset(clases):
        raise ValueError("Las predicciones deben ser códigos de categoría de train.")
    tabla = pd.DataFrame({
        "projectID": parte["projectID"].to_numpy(),
        "nivel": nivel,
        "conjunto": conjunto,
        "y_real": parte[columna].to_numpy(),
        "y_pred": predicciones,
    })
    carpeta = RESULTADOS / "predicciones"
    carpeta.mkdir(parents=True, exist_ok=True)
    ruta = carpeta / f"{experimento}_{conjunto}.csv"
    tabla.to_csv(ruta, index=False)
    return ruta


def cargar_predicciones(ruta, conjuntos):
    """Comprueba esquema, etiquetas, identificadores, orden y clases de un CSV."""
    tabla = pd.read_csv(ruta)
    columnas = ["projectID", "nivel", "conjunto", "y_real", "y_pred"]
    if tabla.empty or tabla.columns.tolist() != columnas:
        raise ValueError(f"Formato de predicciones incorrecto: {ruta}")
    if tabla["nivel"].nunique() != 1 or tabla["conjunto"].nunique() != 1:
        raise ValueError(f"Niveles o conjuntos mezclados: {ruta}")
    nivel, conjunto = int(tabla.nivel.iloc[0]), tabla.conjunto.iloc[0]
    if nivel not in (1, 2) or conjunto not in NOMBRES_CONJUNTOS:
        raise ValueError(f"Nivel o conjunto incorrecto: {ruta}")
    parte = conjuntos[conjunto]
    columna = f"label_nivel{nivel}"
    if not tabla.projectID.is_unique or not np.array_equal(tabla.projectID, parte.projectID):
        raise ValueError(f"Identificadores u orden incorrectos: {ruta}")
    if not np.array_equal(tabla.y_real, parte[columna]):
        raise ValueError(f"Etiquetas reales incorrectas: {ruta}")
    if not set(tabla.y_pred).issubset(conjuntos["train"][columna]):
        raise ValueError(f"Categorías predichas incorrectas: {ruta}")
    return tabla


def calcular_baseline(conjuntos, nivel, conjunto, guardar=False):
    """Predice la clase mayoritaria de train y, si se solicita, guarda el CSV."""
    columna = f"label_nivel{nivel}"
    y_train = conjuntos["train"][columna]
    y_real = conjuntos[conjunto][columna]
    pred = np.full(len(y_real), int(y_train.mode().iloc[0]), dtype=int)
    experimento = f"baseline_mayoritaria_n{nivel}"
    if guardar:
        guardar_predicciones(experimento, nivel, conjunto, conjuntos, pred)
    return dict(experimento=experimento, representacion="ninguna",
                modelo="clase mayoritaria", nivel=nivel, conjunto=conjunto,
                **evaluar(y_real, pred, clases=sorted(y_train.unique())))


def informe_por_clase(y_real, y_predicha, clases):
    """Desglose completo de precisión, recall, F1 y soporte, incluidas clases sin aciertos."""
    from sklearn.metrics import classification_report

    return pd.DataFrame(classification_report(
        y_real, y_predicha, labels=clases, output_dict=True, zero_division=0,
    )).T


def _codigos_confusion(y_real, y_predicha, clases):
    """Codifica cada par real/predicho como una posición de la matriz de confusión."""
    indices = {codigo: i for i, codigo in enumerate(clases)}
    reales = np.fromiter((indices[c] for c in y_real), dtype=np.int64, count=len(y_real))
    predichas = np.fromiter((indices[c] for c in y_predicha), dtype=np.int64, count=len(y_predicha))
    return reales * len(clases) + predichas


def _metricas_confusion(codigos, k):
    """Métricas sobre todas las clases, con F1 cero si el denominador es cero."""
    matriz = np.bincount(codigos, minlength=k * k).reshape(k, k)
    aciertos = matriz.diagonal()
    denominador = matriz.sum(axis=0) + matriz.sum(axis=1)
    f1 = np.divide(2 * aciertos, denominador, out=np.zeros(k), where=denominador != 0)
    return np.array([aciertos.sum() / matriz.sum(), f1.mean()])


def bootstrap_metricas(tabla, clases, B=1000, semilla=SEMILLA):
    """Intervalos percentiles del 95 % para accuracy y macro-F1."""
    rng = np.random.default_rng(semilla)
    y, p = tabla["y_real"].to_numpy(), tabla["y_pred"].to_numpy()
    clases = list(clases)
    codigos = _codigos_confusion(y, p, clases)
    muestras = np.empty((B, 2))
    for i in range(B):
        idx = rng.integers(0, len(y), len(y))
        muestras[i] = _metricas_confusion(codigos[idx], len(clases))
    resultado = evaluar(y, p, clases)
    for j, metrica in enumerate(("accuracy", "macro_f1")):
        resultado[f"{metrica}_ic"] = tuple(np.percentile(muestras[:, j], [2.5, 97.5]))
    return resultado


def bootstrap_diferencia(tabla_a, tabla_b, clases, B=1000, semilla=SEMILLA):
    """Diferencia observada A-B e intervalo pareado por identificador de proyecto."""
    unidas = tabla_a.merge(tabla_b, on="projectID", suffixes=("_a", "_b"), validate="one_to_one")
    if len(unidas) != len(tabla_a) or len(unidas) != len(tabla_b):
        raise ValueError("Los modelos no tienen los mismos proyectos.")
    if not (unidas.y_real_a == unidas.y_real_b).all():
        raise ValueError("Las etiquetas reales de los modelos no coinciden.")
    y = unidas.y_real_a.to_numpy()
    a, b = unidas.y_pred_a.to_numpy(), unidas.y_pred_b.to_numpy()
    clases = list(clases)
    ma, mb = evaluar(y, a, clases), evaluar(y, b, clases)
    codigos_a = _codigos_confusion(y, a, clases)
    codigos_b = _codigos_confusion(y, b, clases)
    rng = np.random.default_rng(semilla)
    muestras = np.empty((B, 2))
    for i in range(B):
        idx = rng.integers(0, len(y), len(y))
        muestras[i] = (_metricas_confusion(codigos_a[idx], len(clases))
                       - _metricas_confusion(codigos_b[idx], len(clases)))
    resultado = {}
    for j, metrica in enumerate(("accuracy", "macro_f1")):
        bajo, alto = np.percentile(muestras[:, j], [2.5, 97.5])
        resultado[f"dif_{metrica}"] = ma[metrica] - mb[metrica]
        resultado[f"dif_{metrica}_ic"] = (float(bajo), float(alto))
        resultado[f"{metrica}_significativa"] = bool(bajo > 0 or alto < 0)
    return resultado
