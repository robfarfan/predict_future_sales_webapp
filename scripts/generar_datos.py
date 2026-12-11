"""Genera los datos ligeros de la web app desde los CSV de Kaggle.

``sales_train.csv`` pesa casi 100 MB y no se sube al repositorio. Este
script lo agrega por mes, tienda y producto, con la misma limpieza que
usó el modelo, y guarda en ``data/``:

- ``ventas_mensuales.parquet``: unidades e ingresos por mes, tienda y
  producto;
- ``precios_mensuales.parquet``: precio medio por mes y producto;
- ``productos.parquet``: nombre y categoría de cada producto;
- ``tiendas.csv`` y ``categorias.csv``: nombres en español y originales.

Solo hace falta volver a ejecutarlo si cambian los datos o la limpieza::

    python scripts/generar_datos.py ../future-sales/data
"""

from pathlib import Path
import sys

import pandas as pd

DESTINO = Path(__file__).resolve().parents[1] / "data"

# Limpieza decidida en el EDA del proyecto de investigación.
MAPA_TIENDAS = {0: 57, 1: 58, 11: 10}
PRECIO_MAX = 100_000
CANTIDAD_MAX = 1_000
CLAVES = ["date_block_num", "shop_id", "item_id"]


def limpiar(ventas: pd.DataFrame) -> pd.DataFrame:
    """Aplica la misma limpieza que el modelo.

    Args:
        ventas: Contenido de ``sales_train.csv``.

    Returns:
        Ventas sin duplicados ni valores inválidos, con las tiendas
        repetidas unificadas. Las devoluciones se conservan.
    """
    ventas = ventas.drop_duplicates()
    ventas = ventas[
        (ventas["item_price"] > 0)
        & (ventas["item_price"] <= PRECIO_MAX)
        & (ventas["item_cnt_day"] <= CANTIDAD_MAX)
    ]
    return ventas.assign(
        shop_id=ventas["shop_id"].replace(MAPA_TIENDAS),
        ingresos=ventas["item_price"] * ventas["item_cnt_day"],
    )


def agregar(ventas: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Agrega las ventas diarias por mes.

    El precio de un producto en un mes es el promedio de sus precios
    medios por tienda: así lo calcula el modelo.

    Args:
        ventas: Ventas diarias limpias.

    Returns:
        Las ventas por mes, tienda y producto, y los precios por mes y
        producto.
    """
    mensual = ventas.groupby(CLAVES, as_index=False).agg(
        unidades=("item_cnt_day", "sum"),
        ingresos=("ingresos", "sum"),
        precio=("item_price", "mean"),
    )
    precios = (
        mensual.astype({"precio": "float32"})
        .groupby(["date_block_num", "item_id"], as_index=False)["precio"]
        .mean()
    )
    tipos = {"date_block_num": "int8", "shop_id": "int8",
             "item_id": "int16"}
    return (
        mensual.drop(columns="precio").astype(
            tipos | {"unidades": "int16", "ingresos": "float32"}),
        precios.astype({"date_block_num": "int8", "item_id": "int16",
                        "precio": "float32"}),
    )


def main(origen: Path) -> None:
    """Genera todos los archivos de ``data/``.

    Args:
        origen: Carpeta ``data`` del proyecto de investigación.
    """
    DESTINO.mkdir(exist_ok=True)
    ventas = limpiar(pd.read_csv(origen / "raw" / "sales_train.csv"))
    mensual, precios = agregar(ventas)
    opciones = {"index": False, "compression": "zstd",
                "compression_level": 19}
    mensual.to_parquet(DESTINO / "ventas_mensuales.parquet", **opciones)
    precios.to_parquet(DESTINO / "precios_mensuales.parquet", **opciones)

    productos = pd.read_csv(origen / "raw" / "items.csv")
    productos["item_name"] = productos["item_name"].str.split().str.join(" ")
    productos.to_parquet(DESTINO / "productos.parquet", **opciones)
    externos = origen / "external"
    pd.read_csv(externos / "shops_traducido.csv").to_csv(
        DESTINO / "tiendas.csv", index=False)
    pd.read_csv(externos / "item_categories_traducido.csv").to_csv(
        DESTINO / "categorias.csv", index=False)

    print(f"Ventas mensuales: {len(mensual):,} filas, "
          f"{mensual['unidades'].sum():,} unidades")
    for archivo in sorted(DESTINO.iterdir()):
        print(f"  {archivo.name:<28} {archivo.stat().st_size / 1e6:.2f} MB")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
