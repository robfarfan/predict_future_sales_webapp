"""Carga de datos (con caché), filtros y agregaciones del dashboard.

No dibuja nada. Las funciones de cálculo reciben y devuelven DataFrames,
así que se prueban sin levantar Streamlit.
"""

from dataclasses import dataclass
from pathlib import Path

import pandas as pd
import streamlit as st

from core.config import CARPETA_DATOS, ULTIMO_MES_HISTORIAL, nombre_mes

TOP_CATEGORIAS = 15
TOP_PRODUCTOS = 15


class ErrorDatos(RuntimeError):
    """Faltan los archivos de datos o están incompletos."""


@dataclass(frozen=True)
class Datos:
    """Datos de la web app.

    Attributes:
        ventas: Ventas por mes, tienda y producto, con su categoría.
        precios: Precio medio por mes y producto.
        tiendas: Nombre visible de cada tienda, por ``shop_id``.
        categorias: Nombre en español por ``item_category_id``.
        productos: Nombre y categoría por ``item_id``.
    """

    ventas: pd.DataFrame
    precios: pd.DataFrame
    tiendas: pd.DataFrame
    categorias: pd.Series
    productos: pd.DataFrame


@dataclass(frozen=True)
class Filtros:
    """Selección del dashboard. Una tupla vacía significa "todos".

    Attributes:
        tiendas: IDs de tienda.
        categorias: IDs de categoría.
        meses: Primer y último mes, ambos incluidos.
    """

    tiendas: tuple[int, ...] = ()
    categorias: tuple[int, ...] = ()
    meses: tuple[int, int] = (0, ULTIMO_MES_HISTORIAL)

    @property
    def activos(self) -> bool:
        """Indica si la selección es distinta del total."""
        return self != Filtros()


@dataclass(frozen=True)
class Indicadores:
    """KPIs de una selección.

    Attributes:
        unidades: Unidades netas vendidas.
        ingresos: Ingresos en rublos.
        promedio_mensual: Unidades promedio por mes del rango.
        mejor_tienda: ID de la tienda con más unidades.
        unidades_mejor_tienda: Unidades de esa tienda.
    """

    unidades: int
    ingresos: float
    promedio_mensual: float
    mejor_tienda: int
    unidades_mejor_tienda: int


def leer_datos(carpeta: Path) -> Datos:
    """Lee los archivos de datos.

    Args:
        carpeta: Carpeta con los archivos de ``scripts/generar_datos.py``.

    Returns:
        Los datos, con los nombres que ve el usuario.

    Raises:
        ErrorDatos: Si falta un archivo o una columna.
    """
    try:
        productos = pd.read_parquet(
            carpeta / "productos.parquet").set_index("item_id")
        ventas = pd.read_parquet(carpeta / "ventas_mensuales.parquet")
        precios = pd.read_parquet(carpeta / "precios_mensuales.parquet")
        tiendas = pd.read_csv(carpeta / "tiendas.csv").set_index("shop_id")
        categorias = pd.read_csv(
            carpeta / "categorias.csv").set_index("item_category_id")

        ids = tiendas.index.astype(str)
        tiendas["etiqueta"] = ids + " · " + tiendas["shop_name_es"]
        tiendas["etiqueta_completa"] = (
            tiendas["etiqueta"] + " (" + tiendas["shop_name"] + ")"
        )
        productos["etiqueta"] = (
            productos.index.astype(str) + " · " + productos["item_name"]
        )
        ventas["item_category_id"] = ventas["item_id"].map(
            productos["item_category_id"]).astype("int8")
        ventas["ingresos"] = ventas["ingresos"].astype("float64")
        # Solo las tiendas con ventas: las duplicadas ya se unificaron.
        tiendas = tiendas.loc[sorted(ventas["shop_id"].unique())]
    except (FileNotFoundError, KeyError) as error:
        raise ErrorDatos(
            f"Datos incompletos en {carpeta}: {error}. Ejecuta "
            "scripts/generar_datos.py."
        ) from error
    return Datos(ventas, precios, tiendas,
                 categorias["item_category_name_es"], productos)


@st.cache_resource(show_spinner="Cargando los datos de ventas...")
def cargar_datos() -> Datos:
    """Lee los datos una sola vez y los comparte entre sesiones.

    Usa ``cache_resource`` y no ``cache_data`` porque son 1.6 millones de
    filas de solo lectura: ``cache_data`` las copiaría en cada
    interacción. Los resultados filtrados sí usan ``cache_data``.

    Returns:
        Los datos compartidos. No se deben modificar.
    """
    return leer_datos(CARPETA_DATOS)


def filtrar(ventas: pd.DataFrame, filtros: Filtros) -> pd.DataFrame:
    """Aplica los filtros del dashboard.

    Args:
        ventas: Ventas por mes, tienda y producto.
        filtros: Selección del usuario.

    Returns:
        Las filas que cumplen todos los filtros.
    """
    mascara = ventas["date_block_num"].between(*filtros.meses)
    if filtros.tiendas:
        mascara &= ventas["shop_id"].isin(filtros.tiendas)
    if filtros.categorias:
        mascara &= ventas["item_category_id"].isin(filtros.categorias)
    return ventas[mascara]


def sumar_por(ventas: pd.DataFrame, columna: str) -> pd.DataFrame:
    """Suma unidades e ingresos por una columna, de mayor a menor.

    Args:
        ventas: Ventas filtradas.
        columna: Columna de agrupación.

    Returns:
        ``unidades`` e ``ingresos``, con la columna como índice.
    """
    return (ventas.groupby(columna)[["unidades", "ingresos"]].sum()
            .sort_values("unidades", ascending=False))


def ventas_por_mes(
    ventas: pd.DataFrame, meses: tuple[int, int]
) -> pd.DataFrame:
    """Serie mensual, con 0 en los meses del rango sin ventas.

    Args:
        ventas: Ventas filtradas.
        meses: Primer y último mes del rango.

    Returns:
        ``unidades`` e ``ingresos`` por ``date_block_num``.
    """
    return (ventas.groupby("date_block_num")[["unidades", "ingresos"]].sum()
            .reindex(range(meses[0], meses[1] + 1), fill_value=0))


def estacionalidad(mensual: pd.DataFrame) -> pd.DataFrame:
    """Promedio de ventas por mes del año.

    Args:
        mensual: Salida de :func:`ventas_por_mes`.

    Returns:
        Promedio de ``unidades`` e ``ingresos`` y número de ``anios``
        promediados, por mes del año (1 a 12).
    """
    mes_del_anio = mensual.index.to_series() % 12 + 1
    grupos = mensual.groupby(mes_del_anio)
    return grupos[["unidades", "ingresos"]].mean().assign(
        anios=grupos.size()).rename_axis("mes")


def matriz_mensual(
    ventas: pd.DataFrame, columna: str, meses: tuple[int, int],
    maximo: int | None = None,
) -> pd.DataFrame:
    """Unidades por mes de cada tienda o categoría, para el heatmap.

    Args:
        ventas: Ventas filtradas.
        columna: ``shop_id`` o ``item_category_id``.
        meses: Primer y último mes del rango.
        maximo: Filas máximas, las de más unidades.

    Returns:
        Una fila por grupo (de mayor a menor) y una columna por mes;
        NaN donde no hubo ventas.
    """
    orden = sumar_por(ventas, columna).index[:maximo]
    return (ventas.pivot_table(index=columna, columns="date_block_num",
                               values="unidades", aggfunc="sum")
            .reindex(index=orden,
                     columns=range(meses[0], meses[1] + 1)))


def calcular_indicadores(
    ventas: pd.DataFrame, meses: tuple[int, int]
) -> Indicadores:
    """Calcula los KPIs de una selección con al menos una venta.

    Args:
        ventas: Ventas filtradas.
        meses: Primer y último mes del rango.

    Returns:
        Los indicadores.
    """
    por_tienda = sumar_por(ventas, "shop_id")["unidades"]
    unidades = int(ventas["unidades"].sum())
    return Indicadores(
        unidades=unidades,
        ingresos=float(ventas["ingresos"].sum()),
        promedio_mensual=unidades / (meses[1] - meses[0] + 1),
        mejor_tienda=int(por_tienda.index[0]),
        unidades_mejor_tienda=int(por_tienda.iloc[0]),
    )


def variacion(valor: float, total: float) -> float:
    """Variación porcentual de un valor contra el total.

    Args:
        valor: Valor de la selección.
        total: Valor sin filtros.

    Returns:
        Porcentaje; por ejemplo, -80 si la selección es la quinta parte.
    """
    return (valor / total - 1) * 100 if total else 0.0


def tabla_filtrada(ventas: pd.DataFrame, datos: Datos) -> pd.DataFrame:
    """Ventas por mes, tienda y categoría, con nombres para negocio.

    Args:
        ventas: Ventas filtradas.
        datos: Datos con los nombres.

    Returns:
        Tabla con las columnas de ``core.config.COLUMNAS_TABLA``.
    """
    claves = ["date_block_num", "shop_id", "item_category_id"]
    tabla = (ventas.groupby(claves, as_index=False)
             [["unidades", "ingresos"]].sum())
    fechas = pd.date_range("2013-01-01", periods=ULTIMO_MES_HISTORIAL + 1,
                           freq="MS")
    return pd.DataFrame({
        "mes": fechas[tabla["date_block_num"]],
        "tienda": tabla["shop_id"].map(datos.tiendas["etiqueta_completa"]),
        "categoria": tabla["item_category_id"].map(datos.categorias),
        "unidades": tabla["unidades"],
        "ingresos": tabla["ingresos"].round(2),
    })


@dataclass(frozen=True)
class Panel:
    """Todo lo que dibuja el dashboard para una selección.

    Attributes:
        vacio: Si ninguna venta cumple los filtros.
        indicadores: KPIs de la selección.
        mensual: Serie mensual.
        tiendas: Ventas por tienda.
        categorias: Ventas de las categorías principales.
        productos: Ventas de los productos principales.
        estacional: Promedio por mes del año.
        mapa_tiendas: Matriz tienda × mes.
        mapa_categorias: Matriz categoría × mes.
        tabla: Datos filtrados para la tabla desplegable.
    """

    vacio: bool = True
    indicadores: Indicadores | None = None
    mensual: pd.DataFrame | None = None
    tiendas: pd.DataFrame | None = None
    categorias: pd.DataFrame | None = None
    productos: pd.DataFrame | None = None
    estacional: pd.DataFrame | None = None
    mapa_tiendas: pd.DataFrame | None = None
    mapa_categorias: pd.DataFrame | None = None
    tabla: pd.DataFrame | None = None


def construir_panel(datos: Datos, filtros: Filtros) -> Panel:
    """Calcula todos los agregados del dashboard.

    Args:
        datos: Datos completos.
        filtros: Selección del usuario.

    Returns:
        El panel, o uno vacío si ninguna venta cumple los filtros.
    """
    ventas = filtrar(datos.ventas, filtros)
    if ventas.empty:
        return Panel()

    def nombrar(tabla: pd.DataFrame, nombres: pd.Series) -> pd.DataFrame:
        return tabla.set_axis(nombres.loc[tabla.index], axis=0)

    nombres_mes = [nombre_mes(m, corto=True)
                   for m in range(filtros.meses[0], filtros.meses[1] + 1)]
    etiquetas = datos.tiendas["etiqueta"]
    mensual = ventas_por_mes(ventas, filtros.meses)
    return Panel(
        vacio=False,
        indicadores=calcular_indicadores(ventas, filtros.meses),
        mensual=mensual,
        tiendas=nombrar(sumar_por(ventas, "shop_id"), etiquetas),
        categorias=nombrar(
            sumar_por(ventas, "item_category_id").head(TOP_CATEGORIAS),
            datos.categorias),
        productos=nombrar(sumar_por(ventas, "item_id").head(TOP_PRODUCTOS),
                          datos.productos["etiqueta"]),
        estacional=estacionalidad(mensual),
        mapa_tiendas=nombrar(
            matriz_mensual(ventas, "shop_id", filtros.meses),
            etiquetas).set_axis(nombres_mes, axis=1),
        mapa_categorias=nombrar(
            matriz_mensual(ventas, "item_category_id", filtros.meses, 25),
            datos.categorias).set_axis(nombres_mes, axis=1),
        tabla=tabla_filtrada(ventas, datos),
    )


@st.cache_data(show_spinner="Calculando...", max_entries=50)
def cargar_panel(filtros: Filtros) -> Panel:
    """Versión con caché de :func:`construir_panel`.

    Args:
        filtros: Selección del usuario.

    Returns:
        El panel de la selección.
    """
    return construir_panel(cargar_datos(), filtros)
