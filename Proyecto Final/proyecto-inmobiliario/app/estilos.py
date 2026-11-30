import streamlit as st
import pandas as pd
from html import escape

# Colores para los gráficos
COLORES = [
    "#0072B2",
    "#E69F00",
    "#009E73",
    "#D55E00",
    "#CC79A7",
    "#56B4E9",
    "#8C6D31",
    "#64748B"
]


# Diseño general
def aplicar_estilos():
    st.markdown("""
    <style>
        .block-container {
            max-width: 1400px;
            padding-top: 3rem;
        }

        .encabezado {
            background: linear-gradient(120deg, #14283D, #234E70);
            padding: 30px;
            border-radius: 14px;
            margin-bottom: 20px;
        }

        .encabezado h1 {
            color: white;
            font-size: 32px;
        }

        .encabezado p {
            color: #D7E4F0;
        }

        [data-testid="stMetric"] {
            background-color: white;
            border: 1px solid #DCE4ED;
            border-left: 4px solid #0072B2;
            padding: 16px;
            border-radius: 12px;
        }

        [data-testid="stMetric"] * {
            color: #14283D !important;
        }

        .archivo-card {
            background-color: white;
            border: 1px solid #DCE4ED;
            border-left: 4px solid #009E73;
            padding: 15px;
            border-radius: 10px;
            color: #14283D;
        }

        .archivo-card small {
            color: #64748B;
        }
    </style>
    """, unsafe_allow_html=True)


# Encabezado de cada página
def encabezado(titulo, descripcion):
    st.markdown(f"""
    <div class="encabezado">
        <p>ANÁLISIS INMOBILIARIO | REGIÓN METROPOLITANA</p>
        <h1>{escape(titulo)}</h1>
        <p>{escape(descripcion)}</p>
    </div>
    """, unsafe_allow_html=True)


# Tarjetas de archivos
def tarjeta_archivo(nombre, filas, columnas):
    st.markdown(f"""
    <div class="archivo-card">
        <strong>{escape(nombre)}</strong>
        <br>
        <small>{filas} registros | {columnas} columnas</small>
    </div>
    """, unsafe_allow_html=True)


# Diseño de los gráficos
def estilo_grafico(figura):

    figura.update_layout(
        template="plotly_white",
        paper_bgcolor="white",
        plot_bgcolor="white",
        font=dict(
            family="Arial",
            color="#14283D"
        ),
        colorway=COLORES,
        margin=dict(
            l=30,
            r=30,
            t=40,
            b=30
        )
    )

    return figura


# Formato de números
def numero(valor, decimales=0):

    if pd.isna(valor):
        return "Sin datos"

    resultado = f"{valor:,.{decimales}f}"

    resultado = resultado.replace(",", "X")
    resultado = resultado.replace(".", ",")
    resultado = resultado.replace("X", ".")

    return resultado


# Corregir caracteres de texto
def corregir_texto(valor):

    if not isinstance(valor, str):
        return valor

    valor = valor.strip()

    for intento in range(2):

        if "Ã" in valor or "Â" in valor or "â" in valor or "ð" in valor:

            try:
                valor = valor.encode("latin1").decode("utf-8")

            except UnicodeError:

                try:
                    valor = valor.encode("cp1252").decode("utf-8")

                except UnicodeError:
                    break

        else:
            break

    return valor


# Pie de página
def pie_pagina():

    # Pie de página desactivado
    pass
