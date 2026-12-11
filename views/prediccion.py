"""Vista Predicción: estimación de ventas con el API."""

from loguru import logger
import streamlit as st

from components import formulario, matriz, par
from components.resultados import mostrar_prediccion, mostrar_predicciones
from components.tema import ESTILOS_PREDICCION
from core.config import URL_API
from services.api import (
    ErrorApi,
    api_disponible,
    predecir_un_par,
    predecir_varios_pares,
)
from services.data import ErrorDatos, cargar_datos
from services.historial import construir_registro, validar_coherencia


@st.cache_data(ttl=10, show_spinner=False)
def estado_api(url: str) -> bool:
    """Consulta ``/health``, con la respuesta en caché 10 segundos."""
    return api_disponible(url)


def revisar(prefijo: str) -> list[str]:
    """Incoherencias del historial de un par."""
    return validar_coherencia(par.leer_valores(prefijo),
                              par.historial_real(prefijo),
                              par.seleccion(prefijo)[0])


def registro_de(prefijo: str) -> dict[str, float | int | None]:
    """Arma el JSON de un par."""
    return construir_registro(*par.seleccion(prefijo),
                              par.leer_valores(prefijo))


def boton_predecir(texto: str, clave: str, bloqueado: bool) -> bool:
    """Dibuja el botón Predecir, alineado a la derecha."""
    with st.container(horizontal=True, horizontal_alignment="right"):
        return st.button(texto, icon=":material/calculate:", key=clave,
                         disabled=bloqueado)


def mostrar_incoherencias(errores: list[str]) -> None:
    """Explica por qué no se puede predecir."""
    if errores:
        st.error("**Corrige estos valores para predecir:**\n\n"
                 + "\n".join(f"- {error}" for error in errores),
                 icon=":material/error:")


def pestana_un_par() -> None:
    """Formulario de una combinación y su resultado."""
    formulario.dibujar_formulario()
    prefijo = formulario.PREFIJO
    with st.container(border=True):
        st.markdown(f"**Vas a predecir:** {par.resumen(prefijo)}")
    errores = revisar(prefijo)
    mostrar_incoherencias(errores)
    if not boton_predecir("Predecir", "boton_predecir", bool(errores)):
        return
    try:
        with st.spinner("Consultando el API..."):
            prediccion = predecir_un_par(URL_API, registro_de(prefijo))
    except ErrorApi as error:
        st.error(str(error), icon=":material/error:")
    else:
        mostrar_prediccion(prediccion, par.resumen(prefijo))


def pestana_varios_pares() -> None:
    """Matriz de varias combinaciones y sus resultados."""
    prefijos = matriz.prefijos()
    matriz.dibujar_botones(len(prefijos))
    matriz.dibujar_matriz(prefijos)
    with st.container(border=True):
        st.markdown("**Vas a predecir:**\n\n" + "\n".join(
            f"- **Par {i}:** {par.resumen(prefijo)}"
            for i, prefijo in enumerate(prefijos, start=1)))
    errores = [f"Par {i}: {error}"
               for i, prefijo in enumerate(prefijos, start=1)
               for error in revisar(prefijo)]
    mostrar_incoherencias(errores)
    cantidad = len(prefijos)
    texto = f"Predecir {cantidad} {'par' if cantidad == 1 else 'pares'}"
    if not boton_predecir(texto, "boton_predecir_lote", bool(errores)):
        return
    try:
        with st.spinner("Consultando el API..."):
            predicciones = predecir_varios_pares(
                URL_API, [registro_de(prefijo) for prefijo in prefijos])
    except ErrorApi as error:
        st.error(str(error), icon=":material/error:")
    else:
        mostrar_predicciones(predicciones,
                             [par.resumen(p) for p in prefijos])


st.html(ESTILOS_PREDICCION)
encabezado, columna_estado = st.columns([4, 1], vertical_alignment="bottom")
encabezado.title("Predicción de ventas")
conectada = estado_api(URL_API)
with columna_estado:
    if conectada:
        st.badge("API conectado", icon=":material/check_circle:",
                 color="green")
    else:
        st.badge("API no disponible", icon=":material/error:", color="red")
st.caption(
    "Estima cuántas unidades venderá un producto en una tienda durante un "
    "mes. El historial y el precio se calculan de los datos al elegir la "
    "combinación; cámbialos para explorar otros escenarios."
)
if not conectada:
    st.warning(
        f"No hay respuesta del API en {URL_API}. Levántalo desde su carpeta "
        "con `uvicorn app.main:app` o cambia la variable de entorno "
        "`SALES_API_URL`.",
        icon=":material/cloud_off:",
    )
try:
    cargar_datos()
except ErrorDatos as error_datos:
    logger.error("{}", error_datos)
    st.error(str(error_datos), icon=":material/error:")
    st.stop()

pestana_uno, pestana_varios = st.tabs([
    ":material/looks_one: Una combinación",
    ":material/view_column: Varias combinaciones",
])
with pestana_uno:
    pestana_un_par()
with pestana_varios:
    pestana_varios_pares()
