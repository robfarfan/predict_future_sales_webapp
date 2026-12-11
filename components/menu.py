"""Menú lateral: una tarjeta por sección, con ícono y descripción."""

import streamlit as st
from streamlit.navigation.page import StreamlitPage

from core.config import (
    DESCRIPCION_APP,
    DORADO_OSCURO,
    NOMBRE_APP,
    OPCIONES_MENU,
    RUTA_LOGO,
)

BARRA = '[data-testid="stSidebar"]'
ESTILOS_MENU = f"""
<style>
[data-testid="stMainBlockContainer"] {{ padding: 3.5rem 2.5rem; }}
{BARRA} [class*="st-key-menu_opcion"] {{
    gap: 0; padding: 0.3rem 0.4rem 0.6rem;
    border: 1px solid rgba(201, 169, 106, 0.28); border-radius: 0.6rem;
}}
{BARRA} [data-testid="stPageLink"] p {{
    font-size: 1.1rem; font-weight: 600;
}}
{BARRA} [data-testid="stPageLink"] [data-testid="stIconMaterial"] {{
    font-size: 1.5rem;
}}
{BARRA} [class*="st-key-menu_opcion"] [data-testid="stCaptionContainer"] {{
    padding: 0 0.5rem 0 2.6rem;
}}
{BARRA} .st-key-menu_opcion_activa {{
    border-left: 4px solid {DORADO_OSCURO};
    background: rgba(201, 169, 106, 0.14);
}}
{BARRA} .st-key-menu_opcion_activa [data-testid="stPageLink"] p,
{BARRA} .st-key-menu_opcion_activa [data-testid="stIconMaterial"] {{
    color: {DORADO_OSCURO};
}}
{BARRA} .st-key-menu_logo img {{ border-radius: 0.6rem; }}
{BARRA} .st-key-menu_encabezado h2 {{
    color: {DORADO_OSCURO}; padding-bottom: 0;
}}
</style>
"""


def crear_paginas() -> list[StreamlitPage]:
    """Crea una página por cada sección del menú.

    Returns:
        Las páginas, en el orden de ``OPCIONES_MENU``.
    """
    return [
        st.Page(opcion.vista, title=opcion.titulo, icon=opcion.icono,
                default=opcion.por_defecto)
        for opcion in OPCIONES_MENU
    ]


def dibujar_menu(
    paginas: list[StreamlitPage], activa: StreamlitPage
) -> None:
    """Dibuja el menú lateral.

    Args:
        paginas: Salida de :func:`crear_paginas`.
        activa: Página que se está mostrando.
    """
    st.html(ESTILOS_MENU)
    with st.sidebar:
        with st.container(key="menu_logo"):
            st.image(str(RUTA_LOGO), width="stretch")
        with st.container(key="menu_encabezado"):
            st.header(NOMBRE_APP)
            st.caption(DESCRIPCION_APP)
        st.divider()
        for i, (opcion, pagina) in enumerate(
            zip(OPCIONES_MENU, paginas, strict=True)
        ):
            es_activa = pagina.url_path == activa.url_path
            clave = "activa" if es_activa else str(i)
            with st.container(key=f"menu_opcion_{clave}"):
                st.page_link(pagina, label=opcion.titulo, icon=opcion.icono)
                st.caption(opcion.descripcion)
        st.divider()
        st.caption(":material/dark_mode: Tema claro u oscuro: menú **⋮** "
                   "(arriba a la derecha) → **Settings**.")
