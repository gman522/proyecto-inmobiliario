import json
import re
import runpy

import streamlit as st
import pandas as pd
import joblib
import plotly.express as px

from pathlib import Path

from estilos import (
    aplicar_estilos,
    encabezado,
    estilo_grafico,
    pie_pagina,
    numero,
    corregir_texto
)

st.set_page_config(
    page_title="Predicción Inmobiliaria",
    page_icon="🏠",
    layout="wide"
)

aplicar_estilos()

encabezado(
    "🏠 Predicción de precios inmobiliarios",
    "Estimación del precio de viviendas con dos modelos Random Forest: viviendas promedio y de alto valor."
)


# Valor de la UF al cierre de 2023
uf_2023 = 36789.36

MODELO_FINAL = "Dos modelos (promedio + alto valor)"


# Ubicación de los archivos
raiz = Path(__file__).resolve().parents[2]

carpeta_modelos = raiz / "models"


# Cargar modelos entrenados (se generan con entrenar_modelos.py)
def leer_modelos():

    return {
        "clasificador": joblib.load(carpeta_modelos / "clasificador_segmento.joblib"),
        "promedio": joblib.load(carpeta_modelos / "rf_promedio.joblib"),
        "alto": joblib.load(carpeta_modelos / "rf_alto_valor.joblib"),
    }


@st.cache_resource(show_spinner=False)
def cargar_modelos():

    try:

        return leer_modelos()

    except Exception:

        # Si faltan los modelos o fueron guardados con otra versión de
        # scikit-learn, se entrenan en este computador (1 a 2 minutos).
        with st.spinner("Entrenando los modelos por primera vez (1 a 2 minutos)..."):

            runpy.run_path(str(raiz / "entrenar_modelos.py"))

        st.cache_data.clear()

        return leer_modelos()


# Cargar métricas y configuración
@st.cache_data
def cargar_metricas():

    metricas = pd.read_csv(
        carpeta_modelos / "metricas_segmentos.csv"
    )

    configuracion = json.loads(
        (carpeta_modelos / "configuracion_dos_modelos.json").read_text(encoding="utf-8")
    )

    return metricas, configuracion


try:

    modelos = cargar_modelos()

    metricas_segmentos, config = cargar_metricas()

except Exception as error:

    st.error(
        f"No se pudieron cargar los archivos: {error}. "
        "Ejecuta primero entrenar_modelos.py en la carpeta del proyecto."
    )

    st.stop()


# Nombre legible de la comuna (LasCondes -> Las Condes)
def nombre_comuna(comuna):

    texto = corregir_texto(str(comuna))

    texto = re.sub(r"(?<=[a-záéíóúñ])(?=[A-ZÁÉÍÓÚÑ])", " ", texto)

    texto = texto.replace("ade ", "a de ").replace("éde ", "é de ")

    return texto


# COMPARACIÓN DE MODELOS
st.subheader("1. Comparación de modelos")

st.write("""
Se compararon cuatro modelos para evaluar el rendimiento
de las predicciones de precios inmobiliarios.
""")

st.markdown("""
- **Modelo base:** utiliza el promedio de los precios de entrenamiento.
- **Regresión lineal simple:** utiliza la superficie construida.
- **Random Forest único:** utiliza la comuna y las características físicas de la vivienda.
- **Dos modelos (modelo final):** un clasificador estima si la vivienda es de alto valor (≥ 15 mil UF) y luego se usa un Random Forest entrenado para ese segmento.
""")

st.caption(f"""
Los cuatro modelos fueron evaluados utilizando
los mismos {numero(config['n_prueba'])} registros de prueba.
""")


# Segmento a evaluar
segmento = st.radio(
    "Segmento evaluado",
    [
        "Todas",
        "Promedio (< 15 mil UF)",
        "Alto valor (≥ 15 mil UF)"
    ],
    horizontal=True
)

metricas = metricas_segmentos[
    metricas_segmentos["Segmento"] == segmento
].sort_values("Modelo_orden", ascending=False)

metricas = metricas[
    ["Modelo", "MAE (UF)", "RMSE (UF)", "MAPE (%)", "R2", "n"]
]


# Tabla de métricas
st.dataframe(
    metricas.round(4),
    hide_index=True,
    use_container_width=True,
    column_config={
        "R2": "R²",
        "n": "Viviendas de prueba"
    }
)


# Resultados del modelo final
final = metricas[metricas["Modelo"] == MODELO_FINAL].iloc[0]

rf = metricas[metricas["Modelo"] == "Random Forest único"].iloc[0]

mae = final["MAE (UF)"]
rmse = final["RMSE (UF)"]
mape = final["MAPE (%)"]
r2 = final["R2"]


# INDICADORES
st.subheader("Resultados del modelo final (dos modelos)")

col1, col2, col3, col4 = st.columns(4)

col1.metric(
    "MAE",
    f"{numero(mae, 2)} UF",
    f"{numero((mae / rf['MAE (UF)'] - 1) * 100, 1)}% vs Random Forest único",
    delta_color="inverse"
)

col2.metric(
    "RMSE",
    f"{numero(rmse, 2)} UF"
)

col3.metric(
    "MAPE",
    f"{numero(mape, 2)} %"
)

col4.metric(
    "R²",
    numero(r2, 4)
)


# Seleccionar métrica
opciones = [
    "MAE (UF)",
    "RMSE (UF)",
    "MAPE (%)",
    "R²"
]

metrica_seleccionada = st.selectbox(
    "Métrica para comparar",
    opciones
)

if metrica_seleccionada == "R²":

    columna = "R2"

else:

    columna = metrica_seleccionada


# Colores para cada modelo
colores_modelos = {}

for nombre in metricas["Modelo"]:

    if nombre == MODELO_FINAL:

        colores_modelos[nombre] = "#14283D"

    elif nombre == "Random Forest único":

        colores_modelos[nombre] = "#009E73"

    elif "lineal" in nombre.lower():

        colores_modelos[nombre] = "#0072B2"

    else:

        colores_modelos[nombre] = "#E69F00"


# GRÁFICO COMPARATIVO
fig = px.bar(
    metricas,
    x="Modelo",
    y=columna,
    color="Modelo",
    text_auto=".2f",
    color_discrete_map=colores_modelos,
    labels={
        "R2": "R²"
    }
)

fig.update_traces(
    textposition="outside",
    cliponaxis=False
)

fig.update_layout(
    showlegend=False,
    height=450,
    bargap=0.45
)

fig = estilo_grafico(fig)

st.plotly_chart(
    fig,
    use_container_width=True,
    theme=None
)


# Interpretación de las métricas
with st.container(border=True):

    st.markdown("**Interpretación**")

    if metrica_seleccionada == "MAE (UF)":

        st.write("""
        Representa el error absoluto promedio de las
        predicciones en UF. Un valor menor es preferible.
        """)

    elif metrica_seleccionada == "RMSE (UF)":

        st.write("""
        Representa la raíz del error cuadrático medio.
        Penaliza especialmente los errores grandes.
        """)

    elif metrica_seleccionada == "MAPE (%)":

        st.write("""
        Representa el error porcentual absoluto medio
        de las predicciones.
        """)

    else:

        st.write("""
        Indica qué tan bien se ajustan las predicciones
        a los valores observados respecto a una referencia
        constante. Un valor mayor indica un mejor ajuste.
        """)


st.success("""
Separar en dos modelos reduce el error frente al Random Forest único,
sobre todo en las viviendas promedio. En las viviendas de alto valor
el error se mantiene similar.
""")


with st.expander("Clasificador de segmento (primer paso del modelo final)"):

    clasif = config["clasificador"]

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Accuracy", f"{numero(clasif['accuracy'] * 100, 1)} %")
    c2.metric("Precision", f"{numero(clasif['precision'] * 100, 1)} %")
    c3.metric("Recall", f"{numero(clasif['recall'] * 100, 1)} %")
    c4.metric("ROC-AUC", numero(clasif["roc_auc"], 3))

    st.caption(f"""
    Se usa el modelo de alto valor solo cuando la probabilidad estimada
    es de {int(config['prob_corte'] * 100)} % o más.
    """)


# ESTIMADOR DE PRECIOS
st.divider()

st.subheader("2. Estimador de precios")

st.write("""
Ingresa las características de una vivienda
para obtener una estimación de su precio.
""")

st.caption("""
Los modelos ya están entrenados. Los archivos cargados
en Contexto no modifican sus parámetros.
""")


# Mostrar valor histórico de la UF
st.info("""
Valor de referencia de la UF al 31 de diciembre
de 2023: $36.789,36 CLP.
""")


# Obtener comunas del modelo
preprocesador = modelos["clasificador"].named_steps["preprocesamiento"]

categorias = preprocesador.named_transformers_["categoricas"]

comunas_modelo = categorias.categories_[0]

comunas = []

for comuna in comunas_modelo:

    if pd.notna(comuna):

        comunas.append(str(comuna))


comunas = sorted(
    comunas,
    key=lambda c: nombre_comuna(c).casefold()
)


# FORMULARIO
with st.form("formulario_prediccion"):

    comuna = st.selectbox(
        "Comuna",
        comunas,
        format_func=nombre_comuna
    )

    col1, col2 = st.columns(2)

    with col1:

        dormitorios = st.number_input(
            "Dormitorios",
            min_value=0,
            value=3,
            step=1
        )

        superficie_construida = st.number_input(
            "Superficie construida (m²)",
            min_value=1.0,
            value=100.0,
            step=1.0
        )

        estacionamientos = st.number_input(
            "Estacionamientos",
            min_value=0,
            value=1,
            step=1
        )

    with col2:

        banos = st.number_input(
            "Baños",
            min_value=0,
            value=2,
            step=1
        )

        superficie_total = st.number_input(
            "Superficie total (m²)",
            min_value=1.0,
            value=200.0,
            step=1.0
        )


    predecir = st.form_submit_button(
        "Estimar precio",
        type="primary",
        use_container_width=True
    )


# REALIZAR PREDICCIÓN
if predecir:

    # Crear tabla con los datos ingresados
    vivienda = pd.DataFrame({
        "Comuna": [comuna],
        "Dorms": [dormitorios],
        "Baths": [banos],
        "Built Area": [superficie_construida],
        "Total Area": [superficie_total],
        "Parking": [estacionamientos]
    })

    try:

        # Paso 1: probabilidad de que sea una vivienda de alto valor
        probabilidad = modelos["clasificador"].predict_proba(vivienda)[0, 1]

        if probabilidad >= config["prob_corte"]:

            segmento_usado = "Alto valor"
            modelo = modelos["alto"]
            rango = config["rango_alto"]

        else:

            segmento_usado = "Promedio"
            modelo = modelos["promedio"]
            rango = config["rango_promedio"]

        # Paso 2: precio estimado con el modelo del segmento
        precio = modelo.predict(vivienda)[0]

        precio_bajo = precio * rango[0]
        precio_alto = precio * rango[1]

        # Convertir a pesos chilenos
        precio_clp = precio * uf_2023


        st.subheader("Resultado de la predicción")

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Precio estimado en UF",
            f"{numero(precio, 2)} UF"
        )

        col2.metric(
            "Rango probable",
            f"{numero(precio_bajo)} a {numero(precio_alto)} UF"
        )

        col3.metric(
            "Modelo utilizado",
            segmento_usado,
            f"Probabilidad de alto valor: {numero(probabilidad * 100)} %",
            delta_color="off"
        )

        st.metric(
            "Equivalente en pesos de 2023",
            f"${numero(precio_clp)} CLP"
        )


        st.write(f"""
        El precio estimado para una vivienda con estas
        características en **{nombre_comuna(comuna)}** es de
        **{numero(precio, 2)} UF**, equivalente
        aproximadamente a **${numero(precio_clp)} CLP**
        utilizando la UF de cierre de 2023.
        """)

        st.caption("""
        El rango indica dónde quedó el precio real de 8 de cada 10
        viviendas del conjunto de prueba con predicciones parecidas.
        """)

        if segmento_usado == "Alto valor":

            st.warning("""
            Vivienda de alto valor: en este segmento el error del
            modelo es mayor, por lo que la estimación es menos precisa.
            """)

        st.caption("""
        Conversión referencial utilizando el valor de la UF
        al 31 de diciembre de 2023 ($36.789,36).
        No corresponde al valor actual de la UF.
        """)

        st.markdown(
            "[Fuente: Servicio de Impuestos Internos (SII)]"
            "(https://www.sii.cl/valores_y_fechas/uf/uf2023.htm)"
        )

    except Exception as error:

        st.error(
            f"No se pudo realizar la predicción: {error}"
        )


# LIMITACIONES
st.divider()

st.subheader("3. Limitaciones del modelo")

todas = metricas_segmentos[
    (metricas_segmentos["Modelo"] == MODELO_FINAL) &
    (metricas_segmentos["Segmento"] == "Todas")
].iloc[0]

alto_valor = metricas_segmentos[
    (metricas_segmentos["Modelo"] == MODELO_FINAL) &
    (metricas_segmentos["Segmento"] == "Alto valor (≥ 15 mil UF)")
].iloc[0]

st.markdown(f"""
- El modelo final presenta un MAPE de aproximadamente {numero(todas['MAPE (%)'], 2)} % en los datos de prueba.
- En viviendas de alto valor el error promedio sube a {numero(alto_valor['MAE (UF)'])} UF.
- No considera el estado de conservación ni las terminaciones de las viviendas.
- Puede presentar mayores errores en propiedades poco representadas en el entrenamiento.
- Está orientado a viviendas de la Región Metropolitana.
- La conversión a pesos chilenos utiliza un valor histórico de la UF.
""")

st.caption("""
El MAPE no representa un margen de error garantizado
para cada predicción individual.
""")

st.warning("""
El precio obtenido corresponde a una estimación
y no reemplaza una tasación profesional.
""")


pie_pagina()
