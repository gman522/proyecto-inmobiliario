import streamlit as st
from estilos import aplicar_estilos, encabezado, pie_pagina

st.set_page_config(
    page_title="Análisis Inmobiliario",
    page_icon="🏠",
    layout="wide"
)

aplicar_estilos()

encabezado(
    "🏠 Análisis del mercado inmobiliario",
    "Visualización y predicción de precios de viviendas en la Región Metropolitana."
)

# Guardar los archivos durante la sesión
if "datasets" not in st.session_state:
    st.session_state["datasets"] = {}

st.subheader("Contexto del proyecto")

st.write("""
El precio de las viviendas puede variar según su ubicación,
superficie, cantidad de dormitorios, baños y estacionamientos.

Este proyecto busca analizar estas características para comprender
el comportamiento de los precios del mercado inmobiliario.
""")

st.subheader("Objetivo")

st.write("""
Analizar los precios de las viviendas de la Región Metropolitana
mediante visualizaciones interactivas y utilizar un modelo de
regresión para estimar el valor de una propiedad en UF.
""")

st.divider()

st.subheader("Secciones del proyecto")

columna1, columna2 = st.columns(2)

with columna1:
    with st.container(border=True):
        st.markdown("### 📂 Contexto y datos")
        st.write("Carga de archivos y descripción de las variables.")

    with st.container(border=True):
        st.markdown("### 📈 Análisis comparativo")
        st.write("Comparación de precios entre comunas y muestras.")

with columna2:
    with st.container(border=True):
        st.markdown("### 📊 Análisis exploratorio")
        st.write("Distribuciones, relaciones y comportamiento de los datos.")

    with st.container(border=True):
        st.markdown("### 🏠 Predicción")
        st.write("Comparación de modelos y estimación de precios.")

st.info("Utiliza el menú lateral para navegar entre las páginas.")

pie_pagina()
