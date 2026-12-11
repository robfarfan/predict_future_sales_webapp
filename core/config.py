"""Configuración de la web app: rutas, URL del API, menú y textos."""

from dataclasses import dataclass
import os
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
CARPETA_DATOS = RAIZ / "data"
RUTA_LOGO = RAIZ / "assets" / "logo_galileo.png"
RUTA_LOG = RAIZ / "logs" / "webapp.log"

# URL del API de predicción; se cambia con la variable de entorno.
URL_API: str = os.getenv("SALES_API_URL", "http://127.0.0.1:8000").rstrip("/")
ESPERA_SALUD: float = 2.0
ESPERA_PREDICCION: float = 30.0

NOMBRE_APP = "Ventas 1C Company"
DESCRIPCION_APP = "Analítica y predicción de ventas por tienda y producto."

# Colores institucionales, ajustados para que se lean en cada tema.
DORADO_CLARO = "#9A7B3F"
DORADO_OSCURO = "#C9A96A"

PRIMER_ANIO = 2013
ULTIMO_MES_HISTORIAL = 33
MES_FUTURO = 34
# El modelo se entrenó desde el mes 12, el primero con historial de un
# año completo.
PRIMER_MES_PREDICCION = 12
MAXIMO_PARES = 8

MESES = ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
         "agosto", "septiembre", "octubre", "noviembre", "diciembre")
MESES_CORTOS = tuple(mes[:3] for mes in MESES)

COLUMNAS_TABLA: dict[str, str] = {
    "mes": "Mes",
    "tienda": "Tienda",
    "categoria": "Categoría",
    "unidades": "Unidades vendidas",
    "ingresos": "Ingresos (₽)",
}


@dataclass(frozen=True)
class OpcionMenu:
    """Una sección del menú lateral.

    Attributes:
        vista: Archivo de la vista, relativo a la raíz.
        titulo: Nombre de la sección.
        icono: Ícono Material de Streamlit.
        descripcion: Frase que explica para qué sirve.
        por_defecto: Si es la vista inicial.
    """

    vista: str
    titulo: str
    icono: str
    descripcion: str
    por_defecto: bool = False


OPCIONES_MENU: tuple[OpcionMenu, ...] = (
    OpcionMenu(
        vista="views/dashboard.py",
        titulo="Dashboard",
        icono=":material/dashboard:",
        descripcion="Analiza las ventas históricas de las tiendas.",
        por_defecto=True,
    ),
    OpcionMenu(
        vista="views/prediccion.py",
        titulo="Predicción",
        icono=":material/online_prediction:",
        descripcion="Estima las ventas de una o varias combinaciones "
                    "de tienda y producto.",
    ),
)


def nombre_mes(bloque: int, corto: bool = False) -> str:
    """Nombre en español de un mes del dataset.

    Args:
        bloque: ``date_block_num`` (0 = enero de 2013).
        corto: Si se abrevia el mes a tres letras.

    Returns:
        Por ejemplo ``"noviembre 2015"`` o ``"nov 2015"``.
    """
    nombres = MESES_CORTOS if corto else MESES
    return f"{nombres[bloque % 12]} {PRIMER_ANIO + bloque // 12}"
