"""Variables de entrada del modelo y su cálculo desde el histórico.

El modelo usa el historial de ventas del par tienda-producto. En lugar
de pedirlo, la app lo calcula para la tienda, el producto y el mes
elegidos, con la misma definición que el pipeline, y deja editarlo para
explorar escenarios. Una variable sin dato vale ``None`` ("No
disponible") y se envía como ``null``.
"""

from dataclasses import dataclass, field

import pandas as pd
import streamlit as st

from core.config import ULTIMO_MES_HISTORIAL
from services.data import Datos, cargar_datos

Valor = float | int | None
Historial = dict[str, Valor]


@dataclass(frozen=True)
class Variable:
    """Una variable numérica de entrada del modelo.

    Attributes:
        columna: Nombre de la columna en el API.
        etiqueta: Nombre para negocio.
        ayuda: Explicación breve.
        maximo: Límite superior del control, según los datos.
        continua: ``True`` para slider (ventas previas y precio) y
            ``False`` para campo numérico con flechas (conteo de meses).
    """

    columna: str
    etiqueta: str
    ayuda: str
    maximo: int
    continua: bool = True


@dataclass(frozen=True)
class Seccion:
    """Grupo plegable de variables.

    Attributes:
        titulo: Título de la sección.
        icono: Ícono Material de Streamlit.
        variables: Variables, en el orden en que aparecen.
    """

    titulo: str
    icono: str
    variables: tuple[Variable, ...] = field(default_factory=tuple)


def _hace(meses: int) -> str:
    """Texto ``"hace n meses"``."""
    return "hace 1 mes" if meses == 1 else f"hace {meses} meses"


LAGS_PAR = (1, 2, 3, 6, 12)
# Los máximos salen de los datos: el valor más alto observado en tiendas
# y categorías y, por sus pocos casos extremos, el percentil 99.9 en las
# ventas del producto y en el precio. Si el historial de un par supera el
# máximo, el control se amplía hasta su valor.
SECCIONES_HISTORIAL: tuple[Seccion, ...] = (
    Seccion(
        "Historial del producto en la tienda", ":material/history:",
        tuple(
            Variable(
                f"ventas_par_lag_{k}", f"Vendidas {_hace(k)}",
                "Unidades de este producto en esta tienda "
                f"{_hace(k)}. El modelo trata igual 20 o más.", 74,
            )
            for k in LAGS_PAR
        ) + (
            Variable(
                "meses_desde_primera_venta_par",
                "Meses desde su primera venta en la tienda",
                "No disponible si la tienda nunca lo ha vendido.", 34,
                continua=False,
            ),
        ),
    ),
    Seccion(
        "Ventas del producto, la tienda y la categoría",
        ":material/storefront:",
        (
            Variable("ventas_item_lag_1", "Producto, todas las tiendas, "
                     "hace 1 mes", "Unidades del producto en toda la "
                     "cadena.", 740),
            Variable("ventas_item_lag_2", "Producto, todas las tiendas, "
                     "hace 2 meses", "Unidades del producto en toda la "
                     "cadena.", 740),
            Variable("ventas_tienda_lag_1", "Tienda, todos los productos, "
                     "hace 1 mes", "Unidades totales de la tienda.",
                     16_318),
            Variable("ventas_categoria_lag_1", "Categoría, todas las "
                     "tiendas, hace 1 mes", "Unidades de la categoría en "
                     "toda la cadena.", 36_277),
            Variable("ventas_tienda_categoria_lag_1", "Categoría en la "
                     "tienda, hace 1 mes", "Unidades de la categoría en "
                     "esta tienda.", 5_129),
            Variable("ventas_tienda_categoria_lag_2", "Categoría en la "
                     "tienda, hace 2 meses", "Unidades de la categoría en "
                     "esta tienda.", 5_129),
        ),
    ),
    Seccion(
        "Precio y antigüedad", ":material/sell:",
        (
            Variable("precio_item_previo", "Último precio conocido (₽)",
                     "Precio medio del producto en el último mes en que "
                     "se vendió.", 18_017),
            Variable(
                "meses_desde_lanzamiento_item",
                "Meses desde el lanzamiento del producto",
                "Meses desde la primera venta en la cadena. No disponible "
                "si es un producto nuevo.", 34, continua=False,
            ),
        ),
    ),
)
VARIABLES: tuple[Variable, ...] = tuple(
    variable for seccion in SECCIONES_HISTORIAL
    for variable in seccion.variables
)


def calcular_historial(
    datos: Datos, mes: int, tienda: int, producto: int
) -> Historial:
    """Calcula el historial de un par con la definición del pipeline.

    Solo usa meses anteriores a ``mes``. Un mes del historial sin ventas
    vale 0; uno fuera del historial, ``None``. Las ventas netas negativas
    (más devoluciones que ventas) se muestran como 0, igual que las trata
    el modelo.

    Args:
        datos: Datos completos.
        mes: Mes a predecir (``date_block_num``).
        tienda: ``shop_id``.
        producto: ``item_id``.

    Returns:
        ``{columna: valor}`` con las variables de ``VARIABLES``.
    """
    ventas = datos.ventas
    categoria = datos.productos.at[producto, "item_category_id"]
    del_producto = ventas[ventas["item_id"] == producto]
    recientes = ventas[ventas["date_block_num"].between(mes - 2, mes - 1)]
    de_tienda = recientes["shop_id"] == tienda
    de_categoria = recientes["item_category_id"] == categoria
    grupos = {
        "par": del_producto[del_producto["shop_id"] == tienda],
        "item": del_producto,
        "tienda": recientes[de_tienda],
        "categoria": recientes[de_categoria],
        "tienda_categoria": recientes[de_tienda & de_categoria],
    }

    historial: Historial = {}
    for variable in VARIABLES:
        if not variable.columna.startswith("ventas_"):
            continue
        nivel, _, lag = (variable.columna.removeprefix("ventas_")
                         .rpartition("_lag_"))
        mes_previo = mes - int(lag)
        if not 0 <= mes_previo <= ULTIMO_MES_HISTORIAL:
            historial[variable.columna] = None
            continue
        grupo = grupos[nivel]
        unidades = grupo.loc[grupo["date_block_num"] == mes_previo,
                             "unidades"].sum()
        historial[variable.columna] = max(int(unidades), 0)

    for columna, grupo in [
        ("meses_desde_primera_venta_par", grupos["par"]),
        ("meses_desde_lanzamiento_item", grupos["item"]),
    ]:
        anteriores = grupo.loc[grupo["date_block_num"] < mes,
                               "date_block_num"]
        historial[columna] = (
            None if anteriores.empty else mes - int(anteriores.min())
        )

    precios = datos.precios[(datos.precios["item_id"] == producto)
                            & (datos.precios["date_block_num"] < mes)]
    historial["precio_item_previo"] = (
        None if precios.empty
        else float(precios.sort_values("date_block_num")["precio"].iloc[-1])
    )
    return historial


@st.cache_data(show_spinner=False, max_entries=500)
def cargar_historial(mes: int, tienda: int, producto: int) -> Historial:
    """Versión con caché de :func:`calcular_historial`.

    Args:
        mes: Mes a predecir.
        tienda: ``shop_id``.
        producto: ``item_id``.

    Returns:
        El historial del par.
    """
    return calcular_historial(cargar_datos(), mes, tienda, producto)


def combinacion_tipica(datos: Datos) -> tuple[int, int, int]:
    """Tienda, categoría y producto de una combinación típica.

    Es la tienda y la categoría con más registros de venta y, dentro de
    ellas, el producto con más meses de venta en el último semestre. No
    se toma el producto más frecuente de toda la cadena porque es una
    bolsa de compras, que no representa a los demás.

    Args:
        datos: Datos completos.

    Returns:
        ``shop_id``, ``item_category_id`` e ``item_id``.
    """
    ventas = datos.ventas
    tienda = int(ventas["shop_id"].mode()[0])
    categoria = int(ventas["item_category_id"].mode()[0])
    grupo: pd.DataFrame = ventas[
        (ventas["shop_id"] == tienda)
        & (ventas["item_category_id"] == categoria)
        & (ventas["date_block_num"] > ULTIMO_MES_HISTORIAL - 6)
    ]
    producto = (grupo.groupby("item_id")["unidades"].agg(["size", "sum"])
                .sort_values(["size", "sum"], ascending=False).index[0])
    return tienda, categoria, int(producto)


# Cada regla: la primera variable no puede superar a la segunda.
_NO_SUPERA: tuple[tuple[str, str, str], ...] = (
    ("ventas_par_lag_1", "ventas_item_lag_1",
     "Hace 1 mes, la tienda no pudo vender más unidades del producto que "
     "toda la cadena."),
    ("ventas_par_lag_2", "ventas_item_lag_2",
     "Hace 2 meses, la tienda no pudo vender más unidades del producto "
     "que toda la cadena."),
    ("ventas_par_lag_1", "ventas_tienda_categoria_lag_1",
     "Hace 1 mes, el producto no pudo vender más que su categoría en la "
     "tienda."),
    ("ventas_par_lag_2", "ventas_tienda_categoria_lag_2",
     "Hace 2 meses, el producto no pudo vender más que su categoría en "
     "la tienda."),
    ("ventas_item_lag_1", "ventas_categoria_lag_1",
     "Hace 1 mes, el producto no pudo vender más que su categoría en "
     "toda la cadena."),
    ("ventas_tienda_categoria_lag_1", "ventas_tienda_lag_1",
     "Hace 1 mes, la categoría no pudo vender más que toda la tienda."),
    ("ventas_tienda_categoria_lag_1", "ventas_categoria_lag_1",
     "Hace 1 mes, la categoría no pudo vender más en la tienda que en "
     "toda la cadena."),
    ("meses_desde_primera_venta_par", "meses_desde_lanzamiento_item",
     "El producto no pudo venderse en la tienda antes de su "
     "lanzamiento."),
)


def validar_coherencia(
    valores: Historial, original: Historial, mes: int
) -> list[str]:
    """Detecta combinaciones imposibles en el historial editado.

    Una regla solo se revisa si el usuario cambió alguna de sus
    variables: el historial real puede incumplirla por las devoluciones
    (por ejemplo, 5 ventas en una tienda y 1 devolución en otra).

    Args:
        valores: Historial del formulario.
        original: Historial calculado de los datos.
        mes: Mes a predecir.

    Returns:
        Un mensaje por cada incoherencia.
    """
    def cambio(*columnas: str) -> bool:
        return any(valores[c] != original[c] for c in columnas)

    errores = []
    for menor, mayor, mensaje in _NO_SUPERA:
        a, b = valores[menor], valores[mayor]
        if cambio(menor, mayor) and a is not None and b is not None:
            if a > b:
                errores.append(mensaje)

    en_tienda, en_cadena = ("meses_desde_primera_venta_par",
                            "meses_desde_lanzamiento_item")
    if (cambio(en_tienda, en_cadena) and valores[en_tienda] is not None
            and valores[en_cadena] is None):
        errores.append("El producto ya se vendió en la tienda, pero su "
                       "lanzamiento no está disponible.")

    for nivel, columna, lugar in [
        ("par", "meses_desde_primera_venta_par", "en la tienda"),
        ("item", "meses_desde_lanzamiento_item", "en la cadena"),
    ]:
        antiguedad = valores[columna]
        for variable in VARIABLES:
            if not variable.columna.startswith(f"ventas_{nivel}_lag_"):
                continue
            lag = int(variable.columna.rpartition("_")[2])
            if (cambio(variable.columna, columna)
                    and (valores[variable.columna] or 0) > 0
                    and (antiguedad is None or antiguedad < lag)):
                errores.append(
                    f"Hay ventas {_hace(lag)}, pero la primera venta "
                    f"{lugar} "
                    + ("no está disponible." if antiguedad is None
                       else f"fue {_hace(int(antiguedad))}.")
                )
        if antiguedad is not None and antiguedad > mes:
            errores.append(
                "La primera venta no puede ser anterior a enero de 2013.")
    return errores


def construir_registro(
    mes: int, tienda: int, producto: int, valores: Historial
) -> dict[str, Valor]:
    """Arma el JSON de un par, con tipos nativos de Python.

    Args:
        mes: Mes a predecir.
        tienda: ``shop_id``.
        producto: ``item_id``.
        valores: Historial del formulario.

    Returns:
        Las 17 columnas de entrada del API.
    """
    registro: dict[str, Valor] = {
        "date_block_num": int(mes), "shop_id": int(tienda),
        "item_id": int(producto),
    }
    for variable in VARIABLES:
        valor = valores[variable.columna]
        registro[variable.columna] = None if valor is None else float(valor)
    return registro
