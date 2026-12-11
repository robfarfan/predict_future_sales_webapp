"""Formulario de una combinación tienda-producto."""

import streamlit as st

from components import par
from services.historial import (
    SECCIONES_HISTORIAL,
    Historial,
    Variable,
)

PREFIJO = "uno"
COLUMNAS = 3


def _dibujar_slider(variable: Variable) -> None:
    """Slider con la casilla "No disponible" debajo.

    Un slider no puede quedar vacío: con la casilla marcada se desactiva
    y la variable se envía como ``null``.

    Args:
        variable: Variable continua.
    """
    clave = par.clave(PREFIJO, variable.columna)
    clave_nd = par.clave(PREFIJO, f"{variable.columna}_nd")
    clave_slider = par.clave(PREFIJO, f"{variable.columna}_slider")
    maximo = par.maximo_control(PREFIJO, variable)
    tipo = float if variable.columna == par.PRECIO else int
    no_disponible = st.session_state[clave_nd]

    # El valor vive fuera del slider, para que sobreviva a la casilla.
    actual = st.session_state[clave]
    if actual is not None:
        st.session_state[clave_slider] = tipo(min(actual, maximo))
    elif clave_slider not in st.session_state:
        st.session_state[clave_slider] = tipo(0)

    def guardar() -> None:
        vacio = st.session_state[clave_nd]
        st.session_state[clave] = (
            None if vacio else st.session_state[clave_slider])

    st.slider(
        variable.etiqueta, min_value=tipo(0), max_value=tipo(maximo),
        step=tipo(1), format="%.0f" if tipo is float else "%d",
        help=variable.ayuda, key=clave_slider, disabled=no_disponible,
        on_change=guardar,
    )
    st.checkbox("No disponible", key=clave_nd, on_change=guardar)


def dibujar_formulario() -> Historial:
    """Dibuja las secciones plegables con todas las variables.

    Returns:
        El historial elegido, con ``None`` en lo no disponible.
    """
    par.iniciar_par(PREFIJO)
    with st.container(key="formulario"):
        with st.expander(":material/shopping_bag: Tienda y producto"):
            columnas = st.columns(len(par.IDENTIFICACION))
            for columna, (_, dibujar) in zip(columnas, par.IDENTIFICACION,
                                             strict=True):
                with columna:
                    dibujar(PREFIJO)
        with st.expander(":material/calendar_month: Mes a predecir"):
            with st.columns(COLUMNAS)[0]:
                par.elegir_mes(PREFIJO)
        for seccion in SECCIONES_HISTORIAL:
            with st.expander(f"{seccion.icono} {seccion.titulo}"):
                columnas = st.columns(COLUMNAS, gap="medium")
                for i, variable in enumerate(seccion.variables):
                    with columnas[i % COLUMNAS]:
                        if variable.continua:
                            _dibujar_slider(variable)
                        else:
                            par.campo_numerico(PREFIJO, variable)
    return par.leer_valores(PREFIJO)
