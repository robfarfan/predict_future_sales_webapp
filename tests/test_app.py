"""Pruebas de las vistas completas, con los datos reales del repo."""

import pytest
import requests
from streamlit.testing.v1 import AppTest

from components import par
from core.config import RAIZ
from services.historial import VARIABLES
from tests.conftest import UUID, ApiFalsa


@pytest.fixture
def dashboard(api: ApiFalsa) -> AppTest:
    """App en la vista inicial."""
    return AppTest.from_file(str(RAIZ / "app.py"), default_timeout=90).run()


@pytest.fixture
def prediccion(dashboard: AppTest) -> AppTest:
    """App en la vista Predicción."""
    return dashboard.switch_page("views/prediccion.py").run()


def modal(app: AppTest) -> str:
    """HTML de la app, donde aparece el resultado."""
    return " ".join(h.proto.body for h in app.get("html"))


def test_dashboard_completo(dashboard: AppTest) -> None:
    """KPIs del total, sin variación, y los dos filtros arriba."""
    assert not dashboard.exception
    assert dashboard.metric[0].value == "3,646,029"
    assert all(m.delta == "" for m in dashboard.metric)
    assert [m.label for m in dashboard.main.multiselect] == [
        "Tienda", "Categoría de producto"]
    enlaces = dashboard.sidebar.get("page_link")
    assert [e.proto.label for e in enlaces] == ["Dashboard", "Predicción"]


def test_dashboard_sin_api(api: ApiFalsa) -> None:
    """El dashboard funciona con el API apagado."""
    api.fallo = requests.ConnectionError()
    app = AppTest.from_file(str(RAIZ / "app.py"), default_timeout=90).run()
    assert not app.exception and len(app.metric) == 4


def test_filtros_muestran_variacion(dashboard: AppTest) -> None:
    """Con una tienda elegida, cada KPI se compara con el total."""
    app = dashboard.multiselect(key="filtro_tiendas").set_value([31]).run()
    assert app.metric[0].value == "310,777"
    assert app.metric[0].delta == "-91.5 % vs. total"


def test_sin_resultados(dashboard: AppTest) -> None:
    """Una selección vacía avisa en lugar de fallar."""
    dashboard.multiselect(key="filtro_tiendas").set_value([36])
    app = dashboard.select_slider(key="filtro_fechas").set_value(
        (0, 1)).run()
    assert not app.exception
    assert "No hay ventas" in app.warning[0].value


def test_predecir_un_par(prediccion: AppTest, api: ApiFalsa) -> None:
    """Envía las 17 columnas y muestra unidades, fecha y UUID."""
    assert not prediccion.exception
    app = prediccion.button(key="boton_predecir").click().run()
    assert len(api.enviado) == 17
    assert api.enviado["date_block_num"] == 34
    html = modal(app)
    assert "2.37" in html and UUID in html
    assert "04/12/2026 - 20:10:36" in html


def test_no_disponible_envia_null(
    prediccion: AppTest, api: ApiFalsa
) -> None:
    """La casilla desactiva el slider y la variable va en null."""
    app = prediccion.checkbox(key="uno_precio_item_previo_nd").check().run()
    assert app.slider(key="uno_precio_item_previo_slider").disabled
    app = app.button(key="boton_predecir").click().run()
    assert api.enviado["precio_item_previo"] is None
    app = app.checkbox(key="uno_precio_item_previo_nd").uncheck().run()
    app.button(key="boton_predecir").click().run()
    assert api.enviado["precio_item_previo"] > 0


def test_editar_el_historial(prediccion: AppTest, api: ApiFalsa) -> None:
    """Se envía el valor del slider, no el calculado."""
    app = prediccion.slider(key="uno_ventas_par_lag_1_slider").set_value(
        7).run()
    app.button(key="boton_predecir").click().run()
    assert api.enviado["ventas_par_lag_1"] == 7


def test_cambiar_producto_recalcula(
    prediccion: AppTest, api: ApiFalsa
) -> None:
    """Otra categoría cambia el producto y su historial."""
    antes = par.par_tipico()[2]
    app = prediccion.selectbox(key="uno_categoria").set_value(71).run()
    assert app.selectbox(key="uno_producto").value != antes
    app.button(key="boton_predecir").click().run()
    bolsa = api.enviado["item_id"]
    assert bolsa == app.selectbox(key="uno_producto").value


def test_incoherencia_bloquea_el_boton(prediccion: AppTest) -> None:
    """No se puede vender en la tienda más que en toda la cadena."""
    app = prediccion.slider(key="uno_ventas_par_lag_1_slider").set_value(
        74).run()
    assert "toda la cadena" in app.error[0].value
    assert app.button(key="boton_predecir").disabled


def test_matriz_agrega_y_quita(prediccion: AppTest, api: ApiFalsa) -> None:
    """De 1 a 8 pares, con los botones desactivados en el límite."""
    app = prediccion
    for _ in range(6):
        app = app.button(key="boton_agregar").click().run()
    assert app.button(key="boton_agregar").disabled
    boton = app.button(key="boton_predecir_lote")
    assert boton.label == "Predecir 8 pares"
    app = boton.click().run()
    assert len(api.enviado) == 8 and "Par 8" in modal(app)
    for _ in range(7):
        app = app.button(key="boton_quitar").click().run()
    assert app.button(key="boton_quitar").disabled
    assert app.button(key="boton_predecir_lote").label == "Predecir 1 par"


def test_celda_vacia_es_null(prediccion: AppTest, api: ApiFalsa) -> None:
    """En la matriz, borrar un campo lo envía en null."""
    celda = "lote1_ventas_par_lag_2"
    app = prediccion.number_input(key=celda).set_value(None).run()
    app.button(key="boton_predecir_lote").click().run()
    assert api.enviado[1]["ventas_par_lag_2"] is None
    assert api.enviado[0]["ventas_par_lag_2"] is not None


def test_api_apagado(prediccion: AppTest, api: ApiFalsa) -> None:
    """Al predecir sin API, el mensaje dice qué hacer."""
    api.fallo = requests.ConnectionError()
    app = prediccion.button(key="boton_predecir").click().run()
    assert "no está corriendo" in app.error[0].value


def test_todas_las_variables_tienen_control(prediccion: AppTest) -> None:
    """Continuas con slider y conteos con campo numérico."""
    for variable in VARIABLES:
        if variable.continua:
            prediccion.slider(key=f"uno_{variable.columna}_slider")
        else:
            prediccion.number_input(key=f"uno_{variable.columna}")
        prediccion.number_input(key=f"lote0_{variable.columna}")
