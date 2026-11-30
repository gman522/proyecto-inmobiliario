import streamlit as st
import pandas as pd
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
    page_title="Análisis Comparativo",
    page_icon="📈",
    layout="wide"
)

aplicar_estilos()

encabezado(
    "📈 Análisis comparativo",
    "Diferencias de precios entre comunas y muestras."
)

# Recuperar archivos
datasets = st.session_state.get("datasets", {})

if len(datasets) == 0:
    st.warning("Primero debes cargar los archivos en Contexto.")
    st.stop()


# Calcular el precio mediano de cada comuna
resultados = []

for nombre in datasets:

    df = datasets[nombre].copy()

    if "Comuna" in df.columns and "Price_UF" in df.columns:

        df["Price_UF"] = pd.to_numeric(
            df["Price_UF"],
            errors="coerce"
        )

        df = df[
            (df["Price_UF"] > 0) &
            (df["Price_UF"] < float("inf"))
        ]

        resumen = df.groupby("Comuna")["Price_UF"].agg(
            ["median", "size"]
        )

        resumen = resumen.reset_index()

        resumen = resumen.rename(
            columns={
                "median": "Precio mediano",
                "size": "Registros"
            }
        )

        resumen["Fuente"] = nombre

        resultados.append(resumen)


if len(resultados) == 0:
    st.warning("No hay datos válidos para comparar.")
    st.stop()


# Unir los resultados
comparacion = pd.concat(resultados, ignore_index=True)

if comparacion.empty:
    st.warning("No hay precios válidos para comparar.")
    st.stop()


# Filtros
st.sidebar.header("Filtros del análisis")

comunas = comparacion["Comuna"].unique()
comunas = sorted(comunas)

comunas_seleccionadas = st.sidebar.multiselect(
    "Comunas",
    comunas,
    default=comunas
)

datos_filtrados = comparacion[
    comparacion["Comuna"].isin(comunas_seleccionadas)
]


# Gráfico comparativo
st.subheader("1. Precio mediano por comuna")

if not datos_filtrados.empty:

    fig = px.bar(
        datos_filtrados,
        x="Precio mediano",
        y="Comuna",
        color="Fuente",
        barmode="group",
        hover_data=["Registros"],
        color_discrete_sequence=COLORES,
        labels={
            "Precio mediano": "Precio mediano (UF)"
        }
    )

    altura = max(450, len(comunas_seleccionadas) * 30 + 100)

    fig.update_layout(
        height=altura,
        yaxis={"categoryorder": "total ascending"}
    )

    fig = estilo_grafico(fig)

    st.plotly_chart(
        fig,
        use_container_width=True,
        theme=None
    )

    st.write("""
    La mediana permite comparar los precios de publicación
    entre comunas sin depender tanto de los valores extremos.
    """)

else:
    st.info("Selecciona comunas con datos disponibles.")


# Diferencias entre muestras
st.divider()
st.subheader("2. Diferencias de precios entre muestras")

st.write("""
Esta sección permite comparar los precios medianos de
las comunas presentes en dos conjuntos de datos.
""")

archivos = list(comparacion["Fuente"].unique())

if len(archivos) >= 2:

    col1, col2 = st.columns(2)

    archivo_base = col1.selectbox(
        "Muestra base",
        archivos
    )

    archivo_comparativo = col2.selectbox(
        "Muestra comparativa",
        archivos,
        index=1
    )

    if archivo_base == archivo_comparativo:

        st.info("Selecciona dos archivos diferentes.")

    else:

        # Obtener los precios de cada muestra
        base = datos_filtrados[
            datos_filtrados["Fuente"] == archivo_base
        ]

        comparativa = datos_filtrados[
            datos_filtrados["Fuente"] == archivo_comparativo
        ]

        base = base[["Comuna", "Precio mediano"]].copy()
        comparativa = comparativa[["Comuna", "Precio mediano"]].copy()

        base = base.rename(
            columns={"Precio mediano": "Precio base"}
        )

        comparativa = comparativa.rename(
            columns={"Precio mediano": "Precio comparativo"}
        )

        # Unir las muestras por comuna
        diferencias = pd.merge(
            base,
            comparativa,
            on="Comuna",
            how="inner"
        )

        if not diferencias.empty:

            # Calcular las diferencias
            diferencias["Diferencia (UF)"] = (
                diferencias["Precio comparativo"] -
                diferencias["Precio base"]
            )

            diferencias["Diferencia (%)"] = (
                diferencias["Diferencia (UF)"] /
                diferencias["Precio base"]
            ) * 100

            # Clasificar cada resultado
            estados = []

            mayores = 0
            menores = 0
            iguales = 0

            for valor in diferencias["Diferencia (UF)"]:

                if valor > 0:
                    estados.append("Mayor mediana")
                    mayores = mayores + 1

                elif valor < 0:
                    estados.append("Menor mediana")
                    menores = menores + 1

                else:
                    estados.append("Misma mediana")
                    iguales = iguales + 1

            diferencias["Estado"] = estados


            # Indicadores
            col1, col2, col3, col4 = st.columns(4)

            col1.metric("Comunas coincidentes", len(diferencias))
            col2.metric("Mayor mediana", mayores)
            col3.metric("Menor mediana", menores)
            col4.metric("Misma mediana", iguales)


            # Gráfico de diferencias
            diferencias = diferencias.sort_values("Diferencia (UF)")

            fig = px.bar(
                diferencias,
                x="Diferencia (UF)",
                y="Comuna",
                color="Estado",
                hover_data=[
                    "Precio base",
                    "Precio comparativo",
                    "Diferencia (%)"
                ],
                color_discrete_map={
                    "Mayor mediana": "#2563EB",
                    "Menor mediana": "#F59E0B",
                    "Misma mediana": "#64748B"
                }
            )

            fig.add_vline(x=0)

            altura = max(450, len(diferencias) * 30 + 100)

            fig.update_layout(height=altura)

            fig = estilo_grafico(fig)

            st.plotly_chart(
                fig,
                use_container_width=True,
                theme=None
            )


            # Tabla de resultados
            st.subheader("Detalle de las diferencias")

            st.dataframe(
                diferencias.round(2),
                hide_index=True,
                use_container_width=True
            )

            st.caption("""
            Las diferencias corresponden a los precios medianos
            de las muestras. No necesariamente representan
            cambios de precios a través del tiempo.
            """)

        else:
            st.info("No existen comunas coincidentes para estos filtros.")

else:
    st.info("Debes cargar al menos dos archivos válidos.")

pie_pagina()
