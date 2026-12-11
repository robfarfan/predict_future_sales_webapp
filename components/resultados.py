"""Modales con el resultado de las predicciones."""

from html import escape

import streamlit as st

from components.tema import paleta_activa
from services.api import Prediccion

TOPE_MODELO = 20
NOTA = (
    f"El modelo estima de 0 a {TOPE_MODELO} unidades por mes. En productos "
    "que venden más que eso, lee el resultado como \"cerca del máximo\"."
)

ESTILOS = """
<style>
.res {{ text-align: center; padding: 0.25rem 0 0.5rem; }}
.res .rotulo, .res th {{
    font-size: 0.72rem; letter-spacing: 0.1em; text-transform: uppercase;
    opacity: 0.7; font-weight: 600;
}}
.res .cifra {{
    font-size: 3.2rem; font-weight: 700; line-height: 1.15;
    color: {acento}; margin-top: 0.3rem;
}}
.res .detalles {{
    display: grid; grid-template-columns: 1fr 1fr; gap: 1rem;
    text-align: left; margin-top: 1.2rem; padding-top: 1rem;
    border-top: 2px solid {acento};
}}
.res .valor {{ font-size: 0.9rem; margin-top: 0.2rem; }}
.res code {{ font-size: 0.78rem; word-break: break-all; }}
.res table {{ width: 100%; border-collapse: collapse; text-align: left; }}
.res th, .res td {{
    padding: 0.5rem; border-bottom: 1px solid rgba(128, 128, 128, 0.3);
    vertical-align: top;
}}
.res td {{ font-size: 0.86rem; }}
.res td.unidades {{
    font-weight: 700; font-size: 1.05rem; color: {acento};
}}
.res td.fijo, .res td.fijo code {{
    white-space: nowrap; word-break: normal; font-size: 0.76rem;
}}
.res .error {{ font-size: 0.82rem; }}
</style>
"""


def texto_unidades(unidades: float) -> str:
    """Da formato a las unidades estimadas.

    Args:
        unidades: Predicción del modelo, de 0 a 20.

    Returns:
        Dos decimales, o ``"20 o más"`` en el tope del modelo.
    """
    if unidades >= TOPE_MODELO:
        return f"{TOPE_MODELO} o más"
    return f"{unidades:.2f}"


def _estilos() -> str:
    """CSS del modal con el acento del tema activo."""
    return ESTILOS.format(acento=paleta_activa().acento)


@st.dialog("Resultado de la predicción", width="medium")
def mostrar_prediccion(prediccion: Prediccion, resumen: str) -> None:
    """Muestra la predicción de una combinación.

    Args:
        prediccion: Respuesta del API.
        resumen: Tienda, producto y mes predichos.
    """
    st.caption(resumen)
    st.html(f"""{_estilos()}
<div class="res">
  <div class="rotulo">Ventas estimadas del mes</div>
  <div class="cifra">{texto_unidades(prediccion.unidades or 0)}</div>
  <div>unidades</div>
  <div class="detalles">
    <div><div class="rotulo">Fecha y hora</div>
      <div class="valor">{escape(prediccion.fecha)}</div></div>
    <div><div class="rotulo">UUID de la solicitud</div>
      <div class="valor"><code>{escape(prediccion.uuid)}</code></div></div>
  </div>
</div>""")
    st.caption(NOTA)


def tabla_resultados(
    predicciones: list[Prediccion], resumenes: list[str]
) -> str:
    """Arma la tabla HTML de varias combinaciones.

    Args:
        predicciones: Una por par.
        resumenes: Tienda, producto y mes de cada par.

    Returns:
        El HTML, con la columna de error solo si hay alguno.
    """
    con_errores = any(p.error for p in predicciones)
    filas = []
    for i, (p, resumen) in enumerate(
        zip(predicciones, resumenes, strict=True), start=1
    ):
        unidades = "—" if p.unidades is None else texto_unidades(p.unidades)
        error = (f'<td class="error">{escape(p.error or "")}</td>'
                 if con_errores else "")
        filas.append(
            f"<tr><td><b>Par {i}</b><br>{escape(resumen)}</td>"
            f'<td class="unidades">{unidades}</td>'
            f'<td class="fijo">{escape(p.fecha)}</td>'
            f'<td class="fijo"><code>{escape(p.uuid)}</code></td>{error}</tr>')
    titulo_error = "<th>Error</th>" if con_errores else ""
    return (
        '<div class="res"><table><thead><tr><th>Par</th>'
        "<th>Unidades estimadas</th><th>Fecha y hora</th><th>UUID</th>"
        f"{titulo_error}</tr></thead><tbody>{''.join(filas)}</tbody>"
        "</table></div>"
    )


@st.dialog("Resultado de las predicciones", width="large")
def mostrar_predicciones(
    predicciones: list[Prediccion], resumenes: list[str]
) -> None:
    """Muestra las predicciones de varias combinaciones.

    Args:
        predicciones: Una por par.
        resumenes: Tienda, producto y mes de cada par.
    """
    st.html(_estilos() + tabla_resultados(predicciones, resumenes))
    st.caption(NOTA)
