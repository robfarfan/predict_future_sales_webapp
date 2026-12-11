"""Gráficas de Plotly del dashboard.

Cada función recibe datos ya agregados y la paleta del tema, y devuelve
una figura. No llaman a Streamlit.
"""

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from components.tema import Paleta
from core.config import MESES, MESES_CORTOS, nombre_mes

ALTO_BARRA = 24
CORTE_ETIQUETA = 46
MARGEN = {"l": 10, "r": 20, "t": 30, "b": 10}
FORMATO = {"separators": ".,"}


def _recortar(texto: str) -> str:
    """Recorta un nombre largo para el eje."""
    if len(texto) <= CORTE_ETIQUETA:
        return texto
    return texto[:CORTE_ETIQUETA - 1].rstrip() + "…"


def _dos_paneles(titulos: tuple[str, str]) -> go.Figure:
    """Dos paneles con el eje X compartido, en lugar de un doble eje Y."""
    return make_subplots(rows=2, cols=1, shared_xaxes=True,
                         vertical_spacing=0.12, subplot_titles=titulos)


def evolucion_mensual(mensual: pd.DataFrame, paleta: Paleta) -> go.Figure:
    """Unidades e ingresos por mes, en dos paneles alineados.

    Args:
        mensual: ``unidades`` e ``ingresos`` por ``date_block_num``.
        paleta: Colores del tema.

    Returns:
        La figura.
    """
    figura = _dos_paneles(("Unidades vendidas", "Ingresos (₽)"))
    bloques = mensual.index.tolist()
    nombres = [nombre_mes(b) for b in bloques]
    for fila, (columna, formato) in enumerate(
        [("unidades", "%{y:,.0f} unidades"), ("ingresos", "₽ %{y:,.0f}")],
        start=1,
    ):
        figura.add_trace(
            go.Scatter(
                x=bloques, y=mensual[columna], customdata=nombres,
                mode="lines+markers" if len(bloques) > 1 else "markers",
                line={"color": paleta.acento, "width": 2},
                marker={"size": 8, "color": paleta.acento},
                hovertemplate="%{customdata}<br>" + formato
                              + "<extra></extra>",
            ), row=fila, col=1)
    paso = 1 if len(bloques) <= 12 else 3
    marcas = bloques[::paso]
    figura.update_xaxes(
        tickvals=marcas, showgrid=False, showticklabels=True,
        ticktext=[nombre_mes(b, corto=True) for b in marcas])
    figura.update_yaxes(rangemode="tozero")
    figura.update_layout(height=520, showlegend=False, margin=MARGEN,
                         hovermode="x", **FORMATO)
    return figura


def barras(
    ventas: pd.DataFrame, paleta: Paleta, columna: str = "unidades"
) -> go.Figure:
    """Barras horizontales ordenadas, la más alta arriba.

    Args:
        ventas: ``unidades`` e ``ingresos`` por nombre, de mayor a menor.
        paleta: Colores del tema.
        columna: Medida que se dibuja.

    Returns:
        La figura, con una altura proporcional al número de barras.
    """
    nombres = ventas.index.astype(str)
    figura = go.Figure(go.Bar(
        x=ventas[columna], y=[_recortar(n) for n in nombres],
        orientation="h", marker={"color": paleta.acento, "cornerradius": 4},
        customdata=list(zip(nombres, ventas["unidades"],
                            ventas["ingresos"], strict=True)),
        text=ventas[columna], texttemplate="%{x:,.0f}",
        textposition="outside", cliponaxis=False,
        hovertemplate="%{customdata[0]}<br>%{customdata[1]:,.0f} unidades"
                      "<br>₽ %{customdata[2]:,.0f}<extra></extra>",
    ))
    figura.update_yaxes(autorange="reversed", showgrid=False,
                        type="category")
    figura.update_xaxes(showticklabels=False, showgrid=False,
                        zeroline=False)
    figura.update_layout(height=ALTO_BARRA * len(ventas) + 60, bargap=0.3,
                         margin=MARGEN | {"r": 70}, **FORMATO)
    return figura


def mapa_calor(matriz: pd.DataFrame, paleta: Paleta) -> go.Figure:
    """Heatmap de unidades por grupo y mes.

    El color usa la raíz cuadrada de las unidades: con una escala lineal,
    dos tiendas muy grandes dejarían a las demás casi del mismo tono. La
    leyenda y el detalle al pasar el cursor muestran las unidades reales.

    Args:
        matriz: Una fila por tienda o categoría y una columna por mes;
            NaN donde no hubo ventas.
        paleta: Colores del tema.

    Returns:
        La figura. Las celdas sin ventas quedan vacías.
    """
    nombres = matriz.index.astype(str)
    unidades = matriz.to_numpy(dtype=float)
    maximo = max(float(np.nanmax(unidades)), 1.0)
    marcas = maximo * np.array([0, 0.05, 0.25, 0.5, 1])
    detalle = [
        [(nombre, "sin ventas" if np.isnan(valor) else f"{valor:,.0f}")
         for valor in fila]
        for nombre, fila in zip(nombres, unidades, strict=True)
    ]
    figura = go.Figure(go.Heatmap(
        z=np.sqrt(np.clip(unidades, 0, None)), x=matriz.columns,
        y=[_recortar(n) for n in nombres], customdata=detalle,
        zmin=0, zmax=np.sqrt(maximo),
        colorscale=list(paleta.escala), xgap=2, ygap=2, hoverongaps=False,
        colorbar={"title": "Unidades", "thickness": 14, "outlinewidth": 0,
                  "tickvals": np.sqrt(marcas), "len": 420,
                  "ticktext": [f"{m:,.0f}" for m in marcas],
                  "lenmode": "pixels", "yanchor": "top", "y": 1},
        hovertemplate="%{customdata[0]}<br>%{x}: %{customdata[1]} unidades"
                      "<extra></extra>",
    ))
    figura.update_yaxes(autorange="reversed", showgrid=False,
                        type="category")
    figura.update_xaxes(type="category", showgrid=False, side="top",
                        tickangle=-45)
    figura.update_layout(height=22 * len(matriz) + 140,
                         margin=MARGEN | {"t": 60}, **FORMATO)
    return figura


def estacionalidad(promedios: pd.DataFrame, paleta: Paleta) -> go.Figure:
    """Promedio de ventas por mes del año, en dos paneles.

    Args:
        promedios: ``unidades``, ``ingresos`` y ``anios`` por mes (1-12).
        paleta: Colores del tema.

    Returns:
        La figura.
    """
    figura = _dos_paneles(
        ("Unidades promedio por mes", "Ingresos promedio por mes (₽)"))
    textos = [f"{MESES[mes - 1]} (promedio de {anios} "
              f"{'año' if anios == 1 else 'años'})"
              for mes, anios in promedios["anios"].items()]
    for fila, (columna, formato) in enumerate(
        [("unidades", "%{y:,.0f} unidades"), ("ingresos", "₽ %{y:,.0f}")],
        start=1,
    ):
        figura.add_trace(
            go.Bar(
                x=promedios.index, y=promedios[columna], customdata=textos,
                marker={"color": paleta.acento, "cornerradius": 4},
                hovertemplate="%{customdata}<br>" + formato
                              + "<extra></extra>",
            ), row=fila, col=1)
    figura.update_xaxes(tickvals=list(range(1, 13)), ticktext=MESES_CORTOS,
                        range=[0.4, 12.6], showgrid=False,
                        showticklabels=True)
    figura.update_layout(height=480, showlegend=False, bargap=0.3,
                         margin=MARGEN, **FORMATO)
    return figura
