"""Matriz de varias combinaciones: filas = variables, columnas = pares."""

from html import escape

import streamlit as st
from streamlit.delta_generator import DeltaGenerator

from components import par
from core.config import MAXIMO_PARES
from services.historial import SECCIONES_HISTORIAL

CLAVE_PARES = "matriz_pares"
CLAVE_SIGUIENTE = "matriz_siguiente"
PARES_INICIALES = 2
ANCHO_VARIABLE = 1.7


def prefijos() -> list[str]:
    """Prefijo de estado de cada par, en orden.

    Usa un número estable por par, no su posición: así, quitar un par no
    mueve los valores de los demás.

    Returns:
        Los prefijos, creando los pares iniciales la primera vez.
    """
    if CLAVE_PARES not in st.session_state:
        st.session_state[CLAVE_PARES] = list(range(PARES_INICIALES))
        st.session_state[CLAVE_SIGUIENTE] = PARES_INICIALES
    resultado = [f"lote{i}" for i in st.session_state[CLAVE_PARES]]
    for prefijo in resultado:
        par.iniciar_par(prefijo)
    return resultado


def agregar_par() -> None:
    """Agrega un par típico al final, hasta el máximo."""
    if len(st.session_state[CLAVE_PARES]) < MAXIMO_PARES:
        nuevo = st.session_state[CLAVE_SIGUIENTE]
        st.session_state[CLAVE_SIGUIENTE] = nuevo + 1
        st.session_state[CLAVE_PARES] = [
            *st.session_state[CLAVE_PARES], nuevo]


def quitar_par() -> None:
    """Quita el último par; siempre queda al menos uno."""
    pares = st.session_state[CLAVE_PARES]
    if len(pares) > 1:
        par.borrar_par(f"lote{pares[-1]}")
        st.session_state[CLAVE_PARES] = pares[:-1]


def dibujar_botones(cantidad: int) -> None:
    """Dibuja los botones − y +, desactivados en sus límites.

    Args:
        cantidad: Número de pares en la matriz.
    """
    with st.container(horizontal=True, horizontal_alignment="right",
                      vertical_alignment="center"):
        st.caption(f"{cantidad} de {MAXIMO_PARES} pares")
        st.button("", icon=":material/remove:", help="Quitar el último par",
                  on_click=quitar_par, disabled=cantidad <= 1,
                  key="boton_quitar")
        st.button("", icon=":material/add:", help="Agregar un par típico",
                  on_click=agregar_par, disabled=cantidad >= MAXIMO_PARES,
                  key="boton_agregar")


def _fila(variable: str, ayuda: str = "") -> list[DeltaGenerator]:
    """Crea una fila con el nombre de la variable.

    Reserva siempre ``MAXIMO_PARES`` columnas, para que cada par mida lo
    mismo haya uno u ocho.

    Args:
        variable: Nombre de la variable.
        ayuda: Texto que aparece al pasar el cursor.

    Returns:
        Una columna por par.
    """
    columnas = st.columns([ANCHO_VARIABLE] + [1] * MAXIMO_PARES,
                          vertical_alignment="center")
    columnas[0].html(
        f'<div class="variable" title="{escape(ayuda)}">'
        f"{escape(variable)}</div>")
    return columnas[1:]


def _encabezado(cantidad: int) -> None:
    """Dibuja la fila de títulos "Par 1", "Par 2", ..."""
    for i, columna in enumerate(_fila("")[:cantidad], start=1):
        columna.html(f'<div class="par">Par {i}</div>')


def dibujar_matriz(pares: list[str]) -> None:
    """Dibuja la matriz con las mismas secciones que el formulario.

    Args:
        pares: Salida de :func:`prefijos`.
    """
    sufijos = [f" · Par {i}" for i in range(1, len(pares) + 1)]
    with st.container(key="matriz"):
        with st.expander(":material/shopping_bag: Tienda y producto"):
            _encabezado(len(pares))
            for nombre, dibujar in par.IDENTIFICACION:
                for columna, prefijo, sufijo in zip(_fila(nombre), pares,
                                                    sufijos):
                    with columna:
                        dibujar(prefijo, sufijo, compacto=True)
        with st.expander(":material/calendar_month: Mes a predecir"):
            _encabezado(len(pares))
            for columna, prefijo, sufijo in zip(_fila("Mes"), pares,
                                                sufijos):
                with columna:
                    par.elegir_mes(prefijo, sufijo, compacto=True)
        for seccion in SECCIONES_HISTORIAL:
            with st.expander(f"{seccion.icono} {seccion.titulo}"):
                _encabezado(len(pares))
                for variable in seccion.variables:
                    fila = _fila(variable.etiqueta, variable.ayuda)
                    for columna, prefijo, sufijo in zip(fila, pares,
                                                        sufijos):
                        with columna:
                            par.campo_numerico(prefijo, variable, sufijo,
                                               compacto=True)
                st.caption("Un campo vacío significa **No disponible**.")
