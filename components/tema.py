"""Colores según el tema activo y estilos compartidos."""

from dataclasses import dataclass

import streamlit as st

from core.config import DORADO_CLARO, DORADO_OSCURO


@dataclass(frozen=True)
class Paleta:
    """Colores de las gráficas y los modales en un tema.

    Attributes:
        acento: Color de las marcas (una sola serie por gráfica).
        escala: Escala del heatmap, de menos a más unidades. En los dos
            temas, "más" es lo que más contrasta con el fondo.
    """

    acento: str
    escala: tuple[str, ...]


PALETA_CLARA = Paleta(
    DORADO_CLARO, ("#F5F1E8", "#DCCDA4", "#B99B5C", "#8A6B31", "#4E3A14"))
PALETA_OSCURA = Paleta(
    DORADO_OSCURO, ("#26221A", "#54462A", "#8C7240", "#C9A96A", "#F3E3BD"))

# Botón Predecir: 5.5:1 de contraste con el texto blanco.
VERDE = "#1E7B34"
VERDE_HOVER = "#17652A"
CAMPOS = ":is(.st-key-formulario, .st-key-matriz)"
BOTONES = ":is(.st-key-boton_predecir, .st-key-boton_predecir_lote)"

ESTILOS_PREDICCION = f"""
<style>
{CAMPOS} [data-testid="stWidgetLabel"] p {{ font-size: 0.82rem; }}
{CAMPOS} [data-testid="stExpander"] summary p {{
    font-size: 1rem; font-weight: 600;
}}
{BOTONES} button {{
    background-color: {VERDE}; border-color: {VERDE}; color: #FFFFFF;
    font-weight: 600; padding: 0.3rem 1.4rem;
}}
{BOTONES} button:is(:hover, :focus, :active) {{
    background-color: {VERDE_HOVER}; border-color: {VERDE_HOVER};
    color: #FFFFFF;
}}
{BOTONES} button:disabled {{ opacity: 0.45; }}
.st-key-matriz [data-testid="stHorizontalBlock"] {{ gap: 0.4rem; }}
.st-key-matriz [data-testid="stExpanderDetails"]
    [data-testid="stVerticalBlock"] {{ gap: 0.35rem; }}
/* Sin flechas en las variables continuas: no caben en la columna. */
.st-key-matriz :is([class*="_lag_"], [class*="_precio_"])
    [data-testid="stNumberInputContainer"] button {{ display: none; }}
.st-key-matriz [data-testid="stNumberInputContainer"] button {{
    width: 1.5rem;
}}
.st-key-matriz input {{ font-size: 0.82rem; }}
.st-key-matriz .variable {{ font-size: 0.8rem; line-height: 1.2; }}
.st-key-matriz .par {{ font-size: 0.82rem; font-weight: 700; }}
[data-testid="stDialog"] {{ align-items: center; }}
</style>
"""


def es_oscuro() -> bool:
    """Indica si el usuario ve la app en el tema oscuro.

    Returns:
        ``True`` en el tema oscuro.
    """
    return getattr(st.context.theme, "type", None) == "dark"


def paleta_activa() -> Paleta:
    """Paleta del tema que el usuario está viendo.

    Returns:
        La paleta clara u oscura.
    """
    return PALETA_OSCURA if es_oscuro() else PALETA_CLARA
