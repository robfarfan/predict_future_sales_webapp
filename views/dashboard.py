"""Vista Dashboard: analítica de las ventas históricas."""

from loguru import logger
import streamlit as st
from streamlit.delta_generator import DeltaGenerator

from components import graficas
from components.filtros import dibujar_filtros
from components.kpis import dibujar_kpis
from components.tema import paleta_activa
from core.config import COLUMNAS_TABLA
from services.data import (
    TOP_CATEGORIAS,
    TOP_PRODUCTOS,
    ErrorDatos,
    Filtros,
    Panel,
    cargar_datos,
    cargar_panel,
)


def tarjeta(titulo: str, descripcion: str) -> DeltaGenerator:
    """Abre un recuadro con título y una frase que explica la gráfica."""
    recuadro = st.container(border=True)
    recuadro.subheader(titulo)
    recuadro.caption(descripcion)
    return recuadro


def dibujar_graficas(panel: Panel) -> None:
    """Dibuja las gráficas, una por fila y a todo el ancho."""
    paleta = paleta_activa()
    with tarjeta("Evolución mensual de las ventas",
                 "Unidades e ingresos de cada mes. En el total de la cadena, "
                 "el pico es diciembre."):
        st.plotly_chart(graficas.evolucion_mensual(panel.mensual, paleta))
    with tarjeta("Ventas por tienda",
                 "Unidades vendidas en el periodo, de la tienda que más "
                 "vende a la que menos."):
        st.plotly_chart(graficas.barras(panel.tiendas, paleta))
    with tarjeta("Ventas por categoría",
                 f"Las {TOP_CATEGORIAS} categorías con más unidades "
                 "vendidas."):
        st.plotly_chart(graficas.barras(panel.categorias, paleta),
                        key="grafica_categorias")
    with tarjeta("Productos más vendidos",
                 f"Los {TOP_PRODUCTOS} productos con más unidades, con su "
                 "ID y su nombre original."):
        st.plotly_chart(graficas.barras(panel.productos, paleta),
                        key="grafica_productos")
    with tarjeta("Mapa de ventas por mes",
                 "Cuanto más contrasta la celda con el fondo, más unidades. "
                 "Una celda vacía es un mes sin ventas: la tienda estaba "
                 "cerrada o la categoría no se vendía."):
        grupo = st.segmented_control(
            "Ver por", ["Tienda", "Categoría"], default="Tienda",
            required=True, key="mapa_grupo")
        mapa = (panel.mapa_categorias if grupo == "Categoría"
                else panel.mapa_tiendas)
        st.plotly_chart(graficas.mapa_calor(mapa, paleta))
    with tarjeta("Estacionalidad",
                 "Promedio de ventas por mes del año. Noviembre y diciembre "
                 "promedian solo 2013 y 2014, porque los datos terminan en "
                 "octubre de 2015."):
        st.plotly_chart(graficas.estacionalidad(panel.estacional, paleta))
    with st.expander("Ver los datos filtrados",
                     icon=":material/table_chart:"):
        st.dataframe(
            panel.tabla, hide_index=True,
            column_config={
                "mes": st.column_config.DateColumn(
                    COLUMNAS_TABLA["mes"], format="MM/YYYY"),
                "tienda": COLUMNAS_TABLA["tienda"],
                "categoria": COLUMNAS_TABLA["categoria"],
                "unidades": st.column_config.NumberColumn(
                    COLUMNAS_TABLA["unidades"], format="localized"),
                "ingresos": st.column_config.NumberColumn(
                    COLUMNAS_TABLA["ingresos"], format="localized"),
            },
        )


st.title("Dashboard de ventas")
st.caption("Ventas de las tiendas de 1C Company en Rusia, de enero de 2013 a "
           "octubre de 2015. Ingresos en rublos (₽).")
try:
    datos = cargar_datos()
except ErrorDatos as error:
    logger.error("{}", error)
    st.error(str(error), icon=":material/error:")
    st.stop()

filtros = dibujar_filtros(datos)
panel_actual = cargar_panel(filtros)
if panel_actual.vacio:
    st.warning("No hay ventas con esos filtros. Amplía la selección.",
               icon=":material/filter_alt_off:")
    st.stop()
dibujar_kpis(panel_actual.indicadores, cargar_panel(Filtros()).indicadores,
             datos, filtros.activos)
dibujar_graficas(panel_actual)
