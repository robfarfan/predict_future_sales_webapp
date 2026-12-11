"""Entrada de la web app: configuración, menú y vista activa.

Ejecución local, desde la raíz del repositorio::

    streamlit run app.py
"""

import streamlit as st

from components.menu import crear_paginas, dibujar_menu
from core.config import NOMBRE_APP
from core.registro import configurar_logging

configurar_logging()
st.set_page_config(page_title=NOMBRE_APP, page_icon=":material/storefront:",
                   layout="wide")
paginas = crear_paginas()
activa = st.navigation(paginas, position="hidden")
dibujar_menu(paginas, activa)
activa.run()
