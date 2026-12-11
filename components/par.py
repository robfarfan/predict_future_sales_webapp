"""Estado y controles de un par tienda-producto.

Lo comparten el formulario de una combinación y la matriz de varias. Cada
par guarda sus valores en ``st.session_state`` con su propio prefijo. Al
cambiar la tienda, el producto o el mes, el historial se vuelve a
calcular desde los datos.
"""

import math

import streamlit as st

from core.config import (
    MES_FUTURO,
    PRIMER_MES_PREDICCION,
    nombre_mes,
)
from services.data import cargar_datos
from services.historial import (
    VARIABLES,
    Historial,
    Variable,
    cargar_historial,
    combinacion_tipica,
)

OPCIONES_MES = list(range(MES_FUTURO, PRIMER_MES_PREDICCION - 1, -1))
PRECIO = "precio_item_previo"


@st.cache_data(show_spinner=False)
def productos_por_categoria() -> dict[int, list[int]]:
    """Productos de cada categoría, los de venta más reciente primero.

    Returns:
        ``{item_category_id: [item_id, ...]}``.
    """
    datos = cargar_datos()
    ventas = datos.ventas
    orden = (ventas.groupby("item_id")
             .agg(ultimo=("date_block_num", "max"),
                  unidades=("unidades", "sum"))
             .reindex(datos.productos.index, fill_value=-1)
             .assign(categoria=datos.productos["item_category_id"])
             .sort_values(["ultimo", "unidades"], ascending=False))
    return {int(categoria): [int(i) for i in grupo.index]
            for categoria, grupo in orden.groupby("categoria")}


@st.cache_data(show_spinner=False)
def par_tipico() -> tuple[int, int, int]:
    """Combinación típica, con caché.

    Returns:
        ``shop_id``, ``item_category_id`` e ``item_id``.
    """
    return combinacion_tipica(cargar_datos())


def clave(prefijo: str, campo: str) -> str:
    """Clave de estado de un campo de un par."""
    return f"{prefijo}_{campo}"


def seleccion(prefijo: str) -> tuple[int, int, int]:
    """Mes, tienda y producto elegidos en un par."""
    estado = st.session_state
    return (estado[clave(prefijo, "mes")], estado[clave(prefijo, "tienda")],
            estado[clave(prefijo, "producto")])


def historial_real(prefijo: str) -> Historial:
    """Historial del par elegido, calculado de los datos."""
    return cargar_historial(*seleccion(prefijo))


def rellenar_historial(prefijo: str) -> None:
    """Pone en los controles el historial del par elegido.

    Args:
        prefijo: Prefijo de estado del par.
    """
    for columna, valor in historial_real(prefijo).items():
        if columna == PRECIO and valor is not None:
            valor = float(valor)
        st.session_state[clave(prefijo, columna)] = valor
        st.session_state[clave(prefijo, f"{columna}_nd")] = valor is None


def cambiar_categoria(prefijo: str) -> None:
    """Al cambiar la categoría, elige su producto más vigente.

    Args:
        prefijo: Prefijo de estado del par.
    """
    categoria = st.session_state[clave(prefijo, "categoria")]
    st.session_state[clave(prefijo, "producto")] = (
        productos_por_categoria()[categoria][0])
    rellenar_historial(prefijo)


def iniciar_par(prefijo: str) -> None:
    """Pone una combinación típica en un par que aún no tiene valores.

    Args:
        prefijo: Prefijo de estado del par.
    """
    if clave(prefijo, "tienda") in st.session_state:
        return
    tienda, categoria, producto = par_tipico()
    st.session_state[clave(prefijo, "tienda")] = tienda
    st.session_state[clave(prefijo, "categoria")] = categoria
    st.session_state[clave(prefijo, "producto")] = producto
    st.session_state[clave(prefijo, "mes")] = MES_FUTURO
    rellenar_historial(prefijo)


def borrar_par(prefijo: str) -> None:
    """Borra los valores de un par.

    Args:
        prefijo: Prefijo de estado del par.
    """
    for nombre in [k for k in st.session_state
                   if str(k).startswith(f"{prefijo}_")]:
        del st.session_state[nombre]


def maximo_control(prefijo: str, variable: Variable) -> int:
    """Máximo del control, ampliado si el historial real lo supera.

    Args:
        prefijo: Prefijo de estado del par.
        variable: Variable del control.

    Returns:
        El límite superior.
    """
    real = historial_real(prefijo)[variable.columna]
    return max(variable.maximo, math.ceil(real or 0))


def _visibilidad(compacto: bool) -> str:
    """En la matriz, la etiqueta queda solo para lectores de pantalla."""
    return "collapsed" if compacto else "visible"


def elegir_tienda(prefijo: str, sufijo: str = "",
                  compacto: bool = False) -> None:
    """Dibuja la lista de tiendas.

    Args:
        prefijo: Prefijo de estado del par.
        sufijo: Texto que distingue la etiqueta en la matriz.
        compacto: Si oculta la etiqueta.
    """
    tiendas = cargar_datos().tiendas
    st.selectbox(
        f"Tienda{sufijo}", options=tiendas.index.tolist(),
        format_func=lambda t: tiendas.at[t, "etiqueta_completa"],
        key=clave(prefijo, "tienda"), on_change=rellenar_historial,
        args=(prefijo,), label_visibility=_visibilidad(compacto),
    )


def elegir_categoria(prefijo: str, sufijo: str = "",
                     compacto: bool = False) -> None:
    """Dibuja la lista de categorías, que acota la de productos.

    Args:
        prefijo: Prefijo de estado del par.
        sufijo: Texto que distingue la etiqueta en la matriz.
        compacto: Si oculta la etiqueta.
    """
    nombres = cargar_datos().categorias
    opciones = sorted(productos_por_categoria(), key=lambda c: nombres[c])
    st.selectbox(
        f"Categoría{sufijo}", options=opciones,
        format_func=lambda c: f"{nombres[c]} ({c})",
        key=clave(prefijo, "categoria"), on_change=cambiar_categoria,
        args=(prefijo,), label_visibility=_visibilidad(compacto),
    )


def elegir_producto(prefijo: str, sufijo: str = "",
                    compacto: bool = False) -> None:
    """Dibuja la lista de productos de la categoría elegida.

    Args:
        prefijo: Prefijo de estado del par.
        sufijo: Texto que distingue la etiqueta en la matriz.
        compacto: Si oculta la etiqueta.
    """
    productos = cargar_datos().productos
    categoria = st.session_state[clave(prefijo, "categoria")]
    st.selectbox(
        f"Producto{sufijo}", options=productos_por_categoria()[categoria],
        format_func=lambda p: productos.at[p, "etiqueta"],
        key=clave(prefijo, "producto"), on_change=rellenar_historial,
        args=(prefijo,), label_visibility=_visibilidad(compacto),
    )


def elegir_mes(prefijo: str, sufijo: str = "",
               compacto: bool = False) -> None:
    """Dibuja la lista de meses que se pueden predecir.

    Args:
        prefijo: Prefijo de estado del par.
        sufijo: Texto que distingue la etiqueta en la matriz.
        compacto: Si oculta la etiqueta.
    """
    st.selectbox(
        f"Mes a predecir{sufijo}", options=OPCIONES_MES,
        format_func=nombre_mes, key=clave(prefijo, "mes"),
        on_change=rellenar_historial, args=(prefijo,),
        label_visibility=_visibilidad(compacto),
    )


IDENTIFICACION = (
    ("Tienda", elegir_tienda),
    ("Categoría", elegir_categoria),
    ("Producto", elegir_producto),
)


def campo_numerico(
    prefijo: str, variable: Variable, sufijo: str = "",
    compacto: bool = False,
) -> None:
    """Dibuja un campo numérico; vacío significa "No disponible".

    Args:
        prefijo: Prefijo de estado del par.
        variable: Variable del control.
        sufijo: Texto que distingue la etiqueta en la matriz.
        compacto: Si oculta la etiqueta.
    """
    es_precio = variable.columna == PRECIO
    tipo = float if es_precio else int
    minimo = 0 if variable.continua else 1
    st.number_input(
        f"{variable.etiqueta}{sufijo}", value=None,
        min_value=tipo(minimo),
        max_value=tipo(maximo_control(prefijo, variable)),
        step=tipo(1), format="%.2f" if es_precio else "%d",
        placeholder="No disp.", help=None if compacto else variable.ayuda,
        key=clave(prefijo, variable.columna),
        label_visibility=_visibilidad(compacto),
    )


def leer_valores(prefijo: str) -> Historial:
    """Valores del historial en los controles de un par.

    Args:
        prefijo: Prefijo de estado del par.

    Returns:
        ``{columna: valor}``, con ``None`` en los no disponibles.
    """
    return {v.columna: st.session_state[clave(prefijo, v.columna)]
            for v in VARIABLES}


def resumen(prefijo: str) -> str:
    """Frase con la tienda, el producto y el mes elegidos.

    Args:
        prefijo: Prefijo de estado del par.

    Returns:
        El texto.
    """
    datos = cargar_datos()
    mes, tienda, producto = seleccion(prefijo)
    return (f"{datos.tiendas.at[tienda, 'etiqueta']} — "
            f"{datos.productos.at[producto, 'etiqueta']} — "
            f"{nombre_mes(mes)}")
