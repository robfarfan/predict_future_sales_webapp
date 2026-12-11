"""Pruebas de los servicios: datos, historial y cliente del API."""

import json
from pathlib import Path

import numpy as np
import pytest
import requests

from components import graficas
from components.tema import PALETA_CLARA, PALETA_OSCURA
from core.config import nombre_mes
from services import api as cliente
from services.data import (
    Datos,
    ErrorDatos,
    Filtros,
    construir_panel,
    estacionalidad,
    filtrar,
    leer_datos,
    matriz_mensual,
    variacion,
    ventas_por_mes,
)
from services.historial import (
    VARIABLES,
    calcular_historial,
    construir_registro,
    validar_coherencia,
)
from tests.conftest import FECHA, UUID, ApiFalsa, RespuestaFalsa

URL = "http://api"


@pytest.mark.parametrize(("filtros", "filas"), [
    (Filtros(), 7),
    (Filtros(tiendas=(6,)), 2),
    (Filtros(categorias=(2,)), 2),
    (Filtros(meses=(1, 3)), 5),
    (Filtros(tiendas=(5,), categorias=(1,), meses=(0, 1)), 2),
    (Filtros(meses=(5, 6)), 0),
])
def test_filtrar(datos: Datos, filtros: Filtros, filas: int) -> None:
    """Cada filtro recorta las filas correctas."""
    assert len(filtrar(datos.ventas, filtros)) == filas


def test_panel(datos: Datos) -> None:
    """Los KPIs y los agregados de la selección completa."""
    panel = construir_panel(datos, Filtros())
    kpis = panel.indicadores
    assert (kpis.unidades, kpis.ingresos) == (28, 2340.0)
    assert kpis.promedio_mensual == pytest.approx(28 / 34)
    assert (kpis.mejor_tienda, kpis.unidades_mejor_tienda) == (5, 17)
    assert panel.tiendas.index.tolist() == ["5 · Uno", "6 · Dos"]
    assert panel.categorias.index.tolist() == ["Juegos", "Cine"]
    assert panel.tabla["unidades"].sum() == 28
    assert construir_panel(datos, Filtros(meses=(5, 6))).vacio


def test_series_y_mapas(datos: Datos) -> None:
    """Los meses sin ventas son 0 en la serie y vacíos en el mapa."""
    mensual = ventas_por_mes(datos.ventas, (0, 12))
    assert mensual["unidades"].tolist()[:4] == [4, 9, 0, 7]
    promedios = estacionalidad(mensual)
    assert promedios.loc[1, "unidades"] == 6.0      # (4 + 8) / 2
    assert promedios.loc[1, "anios"] == 2
    matriz = matriz_mensual(datos.ventas, "shop_id", (0, 3))
    assert matriz.shape == (2, 4) and np.isnan(matriz.loc[6, 0])


def test_variacion_y_meses() -> None:
    """Variación contra el total y nombres en español."""
    assert variacion(20, 100) == pytest.approx(-80)
    assert variacion(5, 0) == 0
    assert nombre_mes(34) == "noviembre 2015"
    assert nombre_mes(0, corto=True) == "ene 2013"


def test_datos_faltantes(tmp_path: Path) -> None:
    """Sin archivos, el error indica cómo generarlos."""
    with pytest.raises(ErrorDatos, match="generar_datos"):
        leer_datos(tmp_path)


@pytest.mark.parametrize("paleta", [PALETA_CLARA, PALETA_OSCURA])
def test_graficas(datos: Datos, paleta: object) -> None:
    """Un solo color por gráfica y dos paneles, sin doble eje Y."""
    panel = construir_panel(datos, Filtros())
    evolucion = graficas.evolucion_mensual(panel.mensual, paleta)
    assert {t.line.color for t in evolucion.data} == {paleta.acento}
    assert evolucion.layout.yaxis2.overlaying is None
    barras = graficas.barras(panel.tiendas, paleta)
    assert list(barras.data[0].x) == [17, 11]
    mapa = graficas.mapa_calor(panel.mapa_tiendas, paleta)
    assert mapa.data[0].customdata[0][0][1] == "4"
    assert graficas.estacionalidad(panel.estacional, paleta).data


def test_historial(datos: Datos) -> None:
    """Los lags salen del mes correcto; fuera del histórico, None."""
    h = calcular_historial(datos, 4, 5, 10)
    assert h["ventas_par_lag_1"] == 0        # -2 neto, se muestra 0
    assert h["ventas_par_lag_2"] == 0        # mes sin ventas
    assert h["ventas_par_lag_3"] == 6
    assert h["ventas_par_lag_6"] is None     # antes de enero de 2013
    assert h["ventas_categoria_lag_1"] == 0
    assert h["ventas_tienda_lag_1"] == 0
    assert h["meses_desde_primera_venta_par"] == 4
    assert h["precio_item_previo"] == 105.0
    assert set(h) == {v.columna for v in VARIABLES}


def test_historial_no_mira_el_futuro(datos: Datos) -> None:
    """En el mes 1, lo vendido desde ese mes no cuenta."""
    h = calcular_historial(datos, 1, 6, 10)
    assert h["ventas_item_lag_1"] == 4
    assert h["meses_desde_primera_venta_par"] is None
    assert h["precio_item_previo"] == 100.0


def test_producto_nuevo(datos: Datos) -> None:
    """Sin ventas previas no hay precio ni antigüedad."""
    h = calcular_historial(datos, 4, 5, 30)
    assert h["precio_item_previo"] is None
    assert h["meses_desde_lanzamiento_item"] is None


def test_registro_es_json(datos: Datos) -> None:
    """Los tipos de numpy se convierten y van las 17 columnas."""
    registro = construir_registro(np.int64(4), np.int64(5), np.int64(10),
                                  calcular_historial(datos, 4, 5, 10))
    assert len(json.loads(json.dumps(registro))) == 17


@pytest.mark.parametrize(("cambios", "texto"), [
    ({"ventas_par_lag_1": 50}, "más unidades del producto"),
    ({"ventas_tienda_categoria_lag_1": 900}, "más que toda la tienda"),
    ({"meses_desde_primera_venta_par": 9}, "antes de su lanzamiento"),
    ({"ventas_par_lag_6": 3}, "Hay ventas hace 6 meses"),
    ({"meses_desde_lanzamiento_item": None}, "no está disponible"),
    ({"meses_desde_lanzamiento_item": 30}, "anterior a enero de 2013"),
])
def test_incoherencias(datos: Datos, cambios: dict, texto: str) -> None:
    """Cada edición imposible se explica."""
    real = calcular_historial(datos, 4, 5, 10)
    errores = validar_coherencia(real | cambios, real, 4)
    assert any(texto in error for error in errores), errores


def test_historial_real_siempre_es_valido(datos: Datos) -> None:
    """Las devoluciones no bloquean un historial sin editar."""
    real = {v.columna: 1 for v in VARIABLES} | {
        "ventas_par_lag_1": 5, "ventas_item_lag_1": 4}
    assert validar_coherencia(real, dict(real), 20) == []


def test_prediccion(api: ApiFalsa) -> None:
    """La fecha se muestra como dd/mm/aaaa - HH:mm:ss."""
    p = cliente.predecir_un_par(URL, {"shop_id": 5})
    assert (p.uuid, p.unidades) == (UUID, 2.37)
    assert p.fecha == "04/12/2026 - 20:10:36"
    assert api.enviado == {"shop_id": 5}


def test_lote_con_error_en_una_fila(api: ApiFalsa) -> None:
    """El error de una fila llega con su par."""
    fila = {"uuid": UUID, "timestamp": FECHA}
    api.respuesta = RespuestaFalsa([
        fila | {"item_cnt_month": 1.5, "error": None},
        fila | {"item_cnt_month": None, "error": "shop_id: falta"}])
    uno, dos = cliente.predecir_varios_pares(URL, [{}, {}])
    assert uno.error is None
    assert dos.unidades is None and dos.error == "shop_id: falta"


@pytest.mark.parametrize(("fallo", "tipo", "texto"), [
    (requests.ConnectionError(), cliente.ErrorConexion, "no está corriendo"),
    (requests.ReadTimeout(), cliente.ErrorTiempo, "tardó más de 30"),
])
def test_fallos_de_red(api: ApiFalsa, fallo: Exception, tipo: type,
                       texto: str) -> None:
    """Conexión y espera tienen mensajes distintos."""
    api.fallo = fallo
    with pytest.raises(tipo, match=texto):
        cliente.predecir_un_par(URL, {})
    assert cliente.api_disponible(URL) is False


@pytest.mark.parametrize(("respuesta", "texto"), [
    (RespuestaFalsa({"detail": [{"loc": ["body", "shop_id"],
                                 "msg": "debe ser un número"}]}, 422),
     "rechazó los datos: shop_id: debe ser un número"),
    (RespuestaFalsa({}, 503), "no pudo cargar el modelo"),
    (RespuestaFalsa({}, 500), "error 500"),
    (RespuestaFalsa(ValueError()), "formato inesperado"),
    (RespuestaFalsa({"otra": 1}), "formato inesperado"),
])
def test_respuestas_con_error(
    api: ApiFalsa, respuesta: RespuestaFalsa, texto: str
) -> None:
    """Cada código se traduce a un mensaje claro."""
    api.respuesta = respuesta
    with pytest.raises(cliente.ErrorApi, match=texto):
        cliente.predecir_un_par(URL, {})


def test_lote_incompleto(api: ApiFalsa) -> None:
    """Si falta un resultado, no se muestra nada a medias."""
    api.respuesta = RespuestaFalsa([])
    with pytest.raises(cliente.ErrorApi, match="cada par"):
        cliente.predecir_varios_pares(URL, [{}])
