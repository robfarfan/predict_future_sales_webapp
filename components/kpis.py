"""Fila de indicadores del dashboard."""

import streamlit as st

from services.data import Datos, Indicadores, variacion


def _abreviar(valor: float) -> str:
    """Abrevia una cifra grande en millones."""
    if abs(valor) >= 1e6:
        return f"{valor / 1e6:,.2f} M"
    return f"{valor:,.0f}"


def dibujar_kpis(
    actual: Indicadores, total: Indicadores, datos: Datos, filtrado: bool
) -> None:
    """Dibuja los cuatro KPIs.

    Con filtros activos, cada uno muestra su variación porcentual contra
    el total sin filtros, en gris: vender menos que el total es lo
    esperado, no algo bueno o malo.

    Args:
        actual: Indicadores de la selección.
        total: Indicadores sin filtros.
        datos: Datos con los nombres de las tiendas.
        filtrado: Si hay filtros activos.
    """
    tienda = actual.mejor_tienda
    valores = [
        ("Unidades vendidas", f"{actual.unidades:,}", actual.unidades,
         total.unidades, "Ventas menos devoluciones."),
        ("Ingresos (₽)", _abreviar(actual.ingresos), actual.ingresos,
         total.ingresos, "Precio por unidades vendidas, en rublos."),
        ("Promedio mensual", f"{actual.promedio_mensual:,.0f} u.",
         actual.promedio_mensual, total.promedio_mensual,
         "Unidades vendidas por mes, en promedio, dentro del rango de "
         "fechas."),
        ("Tienda con más ventas",
         datos.tiendas.at[tienda, "shop_name_es"],
         actual.unidades_mejor_tienda, total.unidades_mejor_tienda,
         f"{datos.tiendas.at[tienda, 'etiqueta_completa']}: "
         f"{actual.unidades_mejor_tienda:,} unidades. La variación compara "
         "con la tienda que más vende sin filtros."),
    ]
    st.html("""<style>
.st-key-kpi_3 [data-testid="stMetricValue"] * {
    font-size: 1.35rem; line-height: 1.3; white-space: normal;
}
[class*="st-key-kpi_"] { height: 100%; }
</style>""")
    columnas = st.columns([1, 1, 1, 1.5])
    for i, (columna, (nombre, texto, valor, base, ayuda)) in enumerate(
        zip(columnas, valores, strict=True)
    ):
        delta = (f"{variacion(valor, base):+.1f} % vs. total"
                 if filtrado else None)
        with columna, st.container(key=f"kpi_{i}", height="stretch"):
            st.metric(nombre, texto, delta=delta, delta_color="off",
                      help=ayuda, border=True, height="stretch")
