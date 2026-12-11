"""Barra de filtros del dashboard, en una fila horizontal."""

import streamlit as st

from core.config import ULTIMO_MES_HISTORIAL, nombre_mes
from services.data import Datos, Filtros


def dibujar_filtros(datos: Datos) -> Filtros:
    """Dibuja los filtros de tienda, categoría y rango de meses.

    Args:
        datos: Datos completos, para las opciones.

    Returns:
        La selección actual. Sin nada elegido, equivale al total.
    """
    meses = list(range(ULTIMO_MES_HISTORIAL + 1))
    categorias = sorted(datos.ventas["item_category_id"].unique(),
                        key=lambda c: datos.categorias[c])
    with st.container(border=True, key="filtros"):
        col_tienda, col_categoria, col_fechas = st.columns(
            [1.2, 1.2, 1.4], gap="medium")
        tiendas = col_tienda.multiselect(
            "Tienda", options=datos.tiendas.index.tolist(),
            format_func=lambda t: datos.tiendas.at[t, "etiqueta_completa"],
            placeholder="Todas las tiendas", key="filtro_tiendas",
        )
        elegidas = col_categoria.multiselect(
            "Categoría de producto", options=[int(c) for c in categorias],
            format_func=lambda c: datos.categorias[c],
            placeholder="Todas las categorías", key="filtro_categorias",
        )
        rango = col_fechas.select_slider(
            "Rango de fechas", options=meses,
            value=(meses[0], meses[-1]),
            format_func=lambda m: nombre_mes(m, corto=True),
            key="filtro_fechas",
        )
    return Filtros(tuple(tiendas), tuple(elegidas), tuple(rango))
