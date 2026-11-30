
import streamlit as st
import pandas as pd
import unicodedata

from estilos import (
    aplicar_estilos,
    encabezado,
    tarjeta_archivo,
    pie_pagina,
    numero,
    corregir_texto
)

st.set_page_config(
    page_title="Contexto y Datos",
    page_icon="📁",
    layout="wide"
)

aplicar_estilos()

encabezado(
    "📁 Contexto y fuentes de datos",
    "Carga y revisión de los conjuntos de datos."
)


# Comunas de la Región Metropolitana
comunas = [
    "Alhué", "Buin", "Calera de Tango", "Cerrillos",
    "Cerro Navia", "Colina", "Conchalí", "Curacaví",
    "El Bosque", "El Monte", "Estación Central",
    "Huechuraba", "Independencia", "Isla de Maipo",
    "La Cisterna", "La Florida", "La Granja",
    "La Pintana", "La Reina", "Lampa", "Las Condes",
    "Lo Barnechea", "Lo Espejo", "Lo Prado", "Macul",
    "Maipú", "María Pinto", "Melipilla", "Ñuñoa",
    "Padre Hurtado", "Paine", "Pedro Aguirre Cerda",
    "Peñaflor", "Peñalolén", "Pirque", "Providencia",
    "Pudahuel", "Puente Alto", "Quilicura",
    "Quinta Normal", "Recoleta", "Renca",
    "San Bernardo", "San Joaquín", "San José de Maipo",
    "San Miguel", "San Pedro", "San Ramón",
    "Santiago", "Talagante", "Tiltil", "Vitacura"
]


# Eliminar tildes y espacios para comparar nombres
def normalizar_nombre(nombre):

    nombre = nombre.casefold()
    nombre = unicodedata.normalize("NFKD", nombre)

    resultado = ""

    for letra in nombre:

        if letra.isalnum():

            resultado = resultado + letra

    return resultado


# Corregir nombres de comunas
def limpiar_comuna(nombre):

    if not isinstance(nombre, str):

        return nombre

    nombre = corregir_texto(nombre)

    for comuna in comunas:

        if normalizar_nombre(nombre) == normalizar_nombre(comuna):

            return comuna

    return nombre


# Limpiar datos
def limpiar_dataset(df):

    nombres_columnas = []

    for columna in df.columns:

        nombre = corregir_texto(str(columna))

        nombres_columnas.append(nombre)

    df.columns = nombres_columnas

    columnas_texto = df.select_dtypes(
        include=["object", "string"]
    ).columns

    for columna in columnas_texto:

        df[columna] = df[columna].apply(corregir_texto)

    if "Comuna" in df.columns:

        df["Comuna"] = df["Comuna"].apply(limpiar_comuna)

    return df


# CONTEXTO
st.subheader("1. Contexto")

st.write("""
Se estudian los precios de publicación de viviendas de la
Región Metropolitana, considerando su ubicación y
características físicas.

El análisis busca identificar diferencias de precios
entre comunas y determinar la relación entre las
características de las viviendas y su valor.
""")


# VALOR DE LA UF
st.subheader("2. Valor de referencia de la UF")

st.write("""
La Unidad de Fomento (UF) es una unidad de medida
utilizada en Chile cuyo valor se reajusta de acuerdo
con la inflación.

Es utilizada frecuentemente para expresar el precio
de las propiedades inmobiliarias.
""")

col1, col2 = st.columns(2)

col1.metric(
    "UF al 1 de enero de 2023",
    "$35.122,26 CLP"
)

col2.metric(
    "UF al 31 de diciembre de 2023",
    "$36.789,36 CLP"
)

st.caption("""
Para las conversiones referenciales del estimador
se utiliza el valor de cierre del año 2023.
""")

st.markdown(
    "[Fuente: Servicio de Impuestos Internos (SII)]"
    "(https://www.sii.cl/valores_y_fechas/uf/uf2023.htm)"
)


# VARIABLES
st.divider()

st.subheader("3. Variables de interés")

col1, col2, col3 = st.columns(3)

with col1:

    with st.container(border=True):

        st.markdown("**Precio**")
        st.caption("Valor de la vivienda en UF")

    with st.container(border=True):

        st.markdown("**Dormitorios**")
        st.caption("Cantidad de dormitorios")


with col2:

    with st.container(border=True):

        st.markdown("**Comuna**")
        st.caption("Ubicación de la vivienda")

    with st.container(border=True):

        st.markdown("**Baños**")
        st.caption("Cantidad de baños")


with col3:

    with st.container(border=True):

        st.markdown("**Superficie**")
        st.caption("Área construida y total en m²")

    with st.container(border=True):

        st.markdown("**Estacionamientos**")
        st.caption("Cantidad de estacionamientos")


# CARGA DE ARCHIVOS
st.divider()

st.subheader("4. Carga de archivos")

st.write("""
Selecciona los conjuntos de datos que deseas utilizar
en las páginas de análisis exploratorio y comparativo.
""")


# Guardar los datos durante la sesión
if "datasets" not in st.session_state:

    st.session_state["datasets"] = {}


# Cargador de archivos
archivos = st.file_uploader(
    "Selecciona tus archivos",
    type=["csv", "xlsx", "xls"],
    accept_multiple_files=True,
    key="archivos"
)


# Leer cada archivo
for archivo in archivos:

    try:

        archivo.seek(0)

        if archivo.name.lower().endswith(".csv"):

            try:

                df = pd.read_csv(
                    archivo,
                    sep=None,
                    engine="python",
                    encoding="utf-8-sig"
                )

            except UnicodeDecodeError:

                archivo.seek(0)

                df = pd.read_csv(
                    archivo,
                    sep=None,
                    engine="python",
                    encoding="cp1252"
                )

        else:

            df = pd.read_excel(archivo)


        # Limpiar datos
        df = limpiar_dataset(df)

        # Guardar archivo
        st.session_state["datasets"][archivo.name] = df

    except Exception as error:

        st.error(
            f"Error al cargar {archivo.name}: {error}"
        )


datasets = st.session_state["datasets"]


# MOSTRAR ARCHIVOS CARGADOS
if len(datasets) > 0:

    st.success(
        f"{len(datasets)} archivos cargados correctamente."
    )

    total_registros = 0

    comunas_encontradas = []

    for nombre in datasets:

        df = datasets[nombre]

        tarjeta_archivo(
            nombre,
            len(df),
            len(df.columns)
        )

        total_registros = total_registros + len(df)

        if "Comuna" in df.columns:

            for comuna in df["Comuna"].dropna().unique():

                if comuna not in comunas_encontradas:

                    comunas_encontradas.append(comuna)


    # RESUMEN DE LOS DATOS
    st.divider()

    st.subheader("5. Resumen de los datos")

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Archivos",
        len(datasets)
    )

    col2.metric(
        "Registros",
        numero(total_registros)
    )

    col3.metric(
        "Comunas",
        len(comunas_encontradas)
    )


    # Seleccionar archivo
    archivo_seleccionado = st.selectbox(
        "Selecciona un archivo",
        list(datasets.keys())
    )

    df = datasets[archivo_seleccionado]


    # Mostrar tabla
    st.dataframe(
        df.head(50),
        hide_index=True,
        use_container_width=True,
        column_config={
            "Price_UF": "Precio (UF)",
            "Price_CLP": "Precio (CLP)",
            "Price_USD": "Precio (USD)",
            "Ubicacion": "Ubicación",
            "Dorms": "Dormitorios",
            "Baths": "Baños",
            "Built Area": "Área construida (m²)",
            "Total Area": "Área total (m²)",
            "Parking": "Estacionamientos",
            "Realtor": "Corredora"
        }
    )

    st.caption("""
    Se muestran los primeros 50 registros.
    El total puede incluir publicaciones repetidas.
    """)

else:

    st.info(
        "Sube uno o más archivos para comenzar."
    )


pie_pagina()
