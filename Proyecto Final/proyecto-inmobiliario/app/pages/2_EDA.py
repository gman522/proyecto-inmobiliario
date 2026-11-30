import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px

from estilos import (
    aplicar_estilos,
    encabezado,
    estilo_grafico,
    pie_pagina,
    numero,
    COLORES
)

st.set_page_config(
    page_title="Análisis Exploratorio",
    page_icon="📊",
    layout="wide"
)

aplicar_estilos()

encabezado(
    "📊 Análisis exploratorio de datos",
    "Exploración de los precios y características de las viviendas."
)

st.write(
    "El análisis exploratorio permite conocer la distribución "
    "de los precios y las relaciones entre las características "
    "de las propiedades de la Región Metropolitana."
)

# CARGA DE DATOS

datasets = st.session_state.get("datasets", {})

if not datasets:
    st.warning("Primero debes cargar los archivos en la página Contexto.")
    st.stop()

# Nombre legible de cada archivo para la leyenda
def nombre_fuente(nombre):

    texto = str(nombre).lower()

    if "precios_casas" in texto or "precios casa" in texto:
        return "Marzo 2023"

    if "web_scrape" in texto or "web scrape" in texto:
        return "Julio 2023"

    return str(nombre)


lista_datos = []

for nombre, datos in datasets.items():
    copia = datos.copy()
    copia["Fuente_Archivo"] = nombre_fuente(nombre)
    lista_datos.append(copia)

df = pd.concat(lista_datos, ignore_index=True)

# LIMPIEZA DE VARIABLES NUMÉRICAS

columnas_numericas = [
    "Price_UF",
    "Dorms",
    "Baths",
    "Built Area",
    "Total Area",
    "Parking"
]

for columna in columnas_numericas:
    if columna in df.columns:
        df[columna] = pd.to_numeric(
            df[columna],
            errors="coerce"
        )

        df[columna] = df[columna].replace(
            [np.inf, -np.inf],
            np.nan
        )

# FILTROS

st.sidebar.header("Filtros del análisis")

comunas = sorted(
    df["Comuna"].dropna().unique().tolist()
)

comunas_seleccionadas = st.sidebar.multiselect(
    "Seleccionar comunas",
    comunas,
    default=comunas
)

df = df[
    df["Comuna"].isin(comunas_seleccionadas)
].copy()

if df.empty:
    st.warning("No existen datos para las comunas seleccionadas.")
    st.stop()

# INDICADORES GENERALES

st.subheader("1. Resumen de los datos")

precios_validos = df[df["Price_UF"] > 0]

superficies_validas = df[df["Built Area"] > 0]

total_registros = len(df)

precio_mediano = precios_validos["Price_UF"].median()

superficie_promedio = superficies_validas["Built Area"].mean()

total_comunas = df["Comuna"].nunique()

col1, col2, col3, col4 = st.columns(4)

col1.metric(
    "Total de registros",
    numero(total_registros)
)

col2.metric(
    "Precio mediano",
    f"{numero(precio_mediano, 2)} UF"
)

col3.metric(
    "Superficie promedio",
    f"{numero(superficie_promedio, 2)} m²"
)

col4.metric(
    "Comunas",
    total_comunas
)

st.divider()

# HISTOGRAMA

st.subheader("2. Distribución de precios")

st.write(
    "El histograma permite identificar los rangos de precios "
    "más frecuentes dentro de los datos seleccionados."
)

intervalos = st.sidebar.slider(
    "Intervalos del histograma",
    min_value=10,
    max_value=100,
    value=50,
    step=5
)

datos_histograma = df[df["Price_UF"] > 0].copy()



if not datos_histograma.empty:

    promedio = datos_histograma["Price_UF"].mean()
    mediana = datos_histograma["Price_UF"].median()

    # Se grafica hasta el percentil 99 para que la cola de precios
    # extremos no comprima el gráfico (promedio y mediana usan todos los datos)
    limite = datos_histograma["Price_UF"].quantile(0.99)

    visibles = datos_histograma[datos_histograma["Price_UF"] <= limite]

    fig = px.histogram(
        visibles,
        x="Price_UF",
        color="Fuente_Archivo",
        nbins=intervalos,
        barmode="stack",
        color_discrete_sequence=COLORES,
        labels={
            "Price_UF": "Precio (UF)",
            "Fuente_Archivo": "Fuente"
        }
    )

    fig.add_vline(
        x=mediana,
        line_dash="dot",
        line_width=2,
        line_color="#009E73",
        annotation_text=f"Mediana: {numero(mediana)} UF",
        annotation_position="top left",
        annotation_font_color="#009E73"
    )

    fig.add_vline(
        x=promedio,
        line_dash="dash",
        line_width=2,
        line_color="#D55E00",
        annotation_text=f"Promedio: {numero(promedio)} UF",
        annotation_position="top right",
        annotation_font_color="#D55E00"
    )

    fig.update_layout(
        height=450,
        yaxis_title="Cantidad de viviendas",
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.08,
            xanchor="right",
            x=1
        ),
        margin=dict(t=70)
    )

    fig = estilo_grafico(fig)

    fig.update_layout(margin=dict(t=80))

    st.plotly_chart(
        fig,
        use_container_width=True,
        theme=None
    )

    excluidas = len(datos_histograma) - len(visibles)

    st.caption(
        f"Se muestran precios hasta {numero(limite)} UF (percentil 99). "
        f"Se omiten {numero(excluidas)} viviendas más caras para que el gráfico se lea mejor; "
        "el promedio y la mediana sí las consideran."
    )

    with st.container(border=True):

        st.markdown("**Interpretación**")

        st.write(
            f"El precio promedio es de "
            f"{numero(promedio, 2)} UF, mientras que "
            f"la mediana corresponde a "
            f"{numero(mediana, 2)} UF."
        )

        if promedio > mediana:
            st.write(
                "La diferencia sugiere una distribución "
                "asimétrica hacia los precios más altos."
            )

        elif promedio < mediana:
            st.write(
                "El promedio es inferior a la mediana, "
                "lo que puede indicar una mayor influencia "
                "de los precios bajos."
            )

        else:
            st.write(
                "El promedio y la mediana presentan "
                "el mismo valor."
            )

else:
    st.warning("No existen precios válidos para graficar.")

st.divider()

# GRÁFICO DE DISPERSIÓN

st.subheader("3. Relación entre superficie y precio")

st.write(
    "Este gráfico permite observar la relación entre "
    "la superficie construida y el precio de las viviendas."
)

datos_dispersion = df[
    (df["Price_UF"] > 0) &
    (df["Built Area"] > 0) &
    (df["Built Area"] <= 1000)
].copy()

if not datos_dispersion.empty:

    fig = px.scatter(
        datos_dispersion,
        x="Built Area",
        y="Price_UF",
        color="Fuente_Archivo",
        opacity=0.6,
        hover_data=[
            "Comuna",
            "Dorms",
            "Baths",
            "Total Area",
            "Parking"
        ],
        color_discrete_sequence=COLORES,
        labels={
            "Built Area": "Superficie construida (m²)",
            "Price_UF": "Precio (UF)",
            "Fuente_Archivo": "Fuente",
            "Dorms": "Dormitorios",
            "Baths": "Baños",
            "Total Area": "Superficie total",
            "Parking": "Estacionamientos"
        }
    )

    fig.update_layout(height=500)

    fig = estilo_grafico(fig)

    st.plotly_chart(
        fig,
        use_container_width=True,
        theme=None
    )

    correlacion = datos_dispersion[
        "Built Area"
    ].corr(
        datos_dispersion["Price_UF"]
    )

    with st.container(border=True):

        st.markdown("**Interpretación**")

        if pd.notna(correlacion):

            st.write(
                f"Coeficiente de correlación de Pearson: "
                f"**{numero(correlacion, 3)}**."
            )

            valor_absoluto = abs(correlacion)

            if valor_absoluto >= 0.7:
                intensidad = "fuerte"

            elif valor_absoluto >= 0.4:
                intensidad = "moderada"

            else:
                intensidad = "débil"

            if correlacion > 0:
                direccion = "positiva"

            elif correlacion < 0:
                direccion = "negativa"

            else:
                direccion = "nula"

            st.write(
                f"Existe una relación lineal "
                f"{direccion} de intensidad {intensidad} "
                "entre la superficie construida y el precio."
            )

        else:
            st.write(
                "No existen suficientes datos variables "
                "para calcular la correlación."
            )

    st.caption(
        "Para facilitar la visualización, se consideran "
        "superficies construidas de hasta 1.000 m²."
    )

else:
    st.warning("No existen datos válidos para este gráfico.")

st.divider()

# GRÁFICO DE VIOLÍN

st.subheader("4. Distribución de precios por comuna")

st.write(
    "El gráfico de violín permite comparar la distribución "
    "de los precios entre distintas comunas."
)

datos_violin = df[df["Price_UF"] > 0].copy()

comunas_disponibles = sorted(
    datos_violin["Comuna"].dropna().unique().tolist()
)

comunas_frecuentes = (
    datos_violin["Comuna"]
    .value_counts()
    .head(8)
    .index
    .tolist()
)

comunas_violin = st.sidebar.multiselect(
    "Comunas para el gráfico de violín",
    comunas_disponibles,
    default=comunas_frecuentes
)

datos_violin = datos_violin[
    datos_violin["Comuna"].isin(comunas_violin)
]

if not datos_violin.empty:

    orden = (
        datos_violin.groupby("Comuna")["Price_UF"]
        .median()
        .sort_values()
        .index
        .tolist()
    )

    fig = px.violin(
        datos_violin,
        x="Price_UF",
        y="Comuna",
        color="Comuna",
        box=False,
        points=False,
        orientation="h",
        category_orders={
            "Comuna": orden
        },
        color_discrete_sequence=COLORES,
        labels={
            "Price_UF": "Precio (UF)",
            "Comuna": "Comuna"
        }
    )

    fig.update_traces(
        meanline_visible=True,
        spanmode="hard",
        opacity=0.8
    )

    fig.update_layout(
        height=max(
            450,
            len(comunas_violin) * 65 + 100
        ),
        showlegend=False
    )

    fig = estilo_grafico(fig)

    st.plotly_chart(
        fig,
        use_container_width=True,
        theme=None
    )

    with st.container(border=True):

        st.markdown("**Interpretación**")

        st.write(
            "Las zonas más anchas del violín representan "
            "una mayor densidad de precios, mientras que "
            "las zonas más estrechas representan una "
            "menor densidad."
        )

        st.write(
            "La línea interior representa el precio promedio "
            "de cada comuna."
        )

        st.write(
            "Esto permite identificar diferencias en los "
            "rangos de precios y la dispersión de las "
            "propiedades entre comunas."
        )

else:
    st.warning(
        "Selecciona al menos una comuna con precios válidos."
    )

pie_pagina()