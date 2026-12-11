"""Cliente HTTP del API de predicción y manejo de errores.

No dibuja nada: devuelve resultados o lanza :class:`ErrorApi` con un
mensaje en español listo para mostrar.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from loguru import logger
import requests

from core.config import ESPERA_PREDICCION, ESPERA_SALUD

FORMATO_API = "%Y-%m-%d %H:%M:%S"
FORMATO_PANTALLA = "%d/%m/%Y - %H:%M:%S"


class ErrorApi(Exception):
    """El API no respondió o respondió con un error."""


class ErrorConexion(ErrorApi):
    """El API no está corriendo."""


class ErrorTiempo(ErrorApi):
    """El API tardó demasiado."""


class ErrorDatosRechazados(ErrorApi):
    """El API rechazó los datos (422)."""


@dataclass(frozen=True)
class Prediccion:
    """Predicción de un par tienda-producto.

    Attributes:
        uuid: Identificador de la solicitud.
        unidades: Unidades estimadas, o ``None`` si el par falló.
        fecha: Fecha y hora de la solicitud, como dd/mm/aaaa - HH:mm:ss.
        error: Motivo del fallo, o ``None``.
    """

    uuid: str
    unidades: float | None
    fecha: str
    error: str | None = None


def api_disponible(url: str) -> bool:
    """Indica si el API responde y tiene el modelo cargado.

    Args:
        url: URL base del API.

    Returns:
        ``True`` si ``/health`` responde 200 con el modelo cargado.
    """
    try:
        respuesta = requests.get(f"{url}/health", timeout=ESPERA_SALUD)
        return respuesta.ok and bool(respuesta.json()["modelo_cargado"])
    except (requests.RequestException, ValueError, KeyError, TypeError):
        return False


def _causa_422(respuesta: requests.Response) -> str:
    """Resume la causa de un rechazo 422.

    Args:
        respuesta: Respuesta del API.

    Returns:
        Texto del tipo ``"shop_id: falta la columna obligatoria"``.
    """
    try:
        return "; ".join(
            f"{error['loc'][-1]}: {error['msg']}"
            for error in respuesta.json()["detail"]
        )
    except (ValueError, KeyError, TypeError, IndexError):
        return "sin detalle"


def _enviar(url: str, ruta: str, cuerpo: Any) -> Any:
    """Hace el POST y traduce los fallos.

    Args:
        url: URL base del API.
        ruta: Endpoint.
        cuerpo: JSON a enviar.

    Returns:
        El JSON de la respuesta.

    Raises:
        ErrorApi: Si falla la conexión, la espera o la solicitud.
    """
    try:
        respuesta = requests.post(f"{url}{ruta}", json=cuerpo,
                                  timeout=ESPERA_PREDICCION)
    except requests.ConnectionError as error:
        logger.warning("Sin conexión con el API en {}", url)
        raise ErrorConexion(
            f"El API no está corriendo en {url}. Levántalo y vuelve a "
            "intentarlo."
        ) from error
    except requests.Timeout as error:
        logger.warning("El API superó {} s", ESPERA_PREDICCION)
        raise ErrorTiempo(
            f"El API tardó más de {ESPERA_PREDICCION:g} segundos en "
            "responder. Inténtalo de nuevo."
        ) from error
    except requests.RequestException as error:
        logger.error("Fallo al llamar al API: {}", error)
        raise ErrorApi("No se pudo completar la solicitud al API.") from error

    if respuesta.status_code == 422:
        causa = _causa_422(respuesta)
        logger.warning("El API rechazó los datos: {}", causa)
        raise ErrorDatosRechazados(f"El API rechazó los datos: {causa}.")
    if respuesta.status_code == 503:
        raise ErrorApi("El API está activo, pero no pudo cargar el modelo.")
    if not respuesta.ok:
        logger.error("El API respondió {}", respuesta.status_code)
        raise ErrorApi(
            f"El API falló al predecir (error {respuesta.status_code})."
        )
    try:
        return respuesta.json()
    except ValueError as error:
        raise ErrorApi("El API respondió en un formato inesperado.") from error


def _leer_prediccion(cuerpo: dict[str, Any]) -> Prediccion:
    """Convierte una respuesta del API.

    Args:
        cuerpo: Objeto con ``uuid``, ``item_cnt_month`` y ``timestamp``.

    Returns:
        La predicción, con la fecha en el formato de pantalla.

    Raises:
        ErrorApi: Si el formato no es el esperado.
    """
    try:
        unidades = cuerpo["item_cnt_month"]
        return Prediccion(
            uuid=str(cuerpo["uuid"]),
            unidades=None if unidades is None else float(unidades),
            fecha=datetime.strptime(cuerpo["timestamp"], FORMATO_API)
            .strftime(FORMATO_PANTALLA),
            error=cuerpo.get("error"),
        )
    except (ValueError, KeyError, TypeError, AttributeError) as error:
        logger.error("Respuesta inesperada del API: {}", cuerpo)
        raise ErrorApi("El API respondió en un formato inesperado.") from error


def predecir_un_par(url: str, registro: dict[str, Any]) -> Prediccion:
    """Predice un par con ``/predict_one_row``.

    Args:
        url: URL base del API.
        registro: Columnas de entrada.

    Returns:
        La predicción.

    Raises:
        ErrorApi: Si el API no responde o rechaza los datos.
    """
    return _leer_prediccion(_enviar(url, "/predict_one_row", registro))


def predecir_varios_pares(
    url: str, registros: list[dict[str, Any]]
) -> list[Prediccion]:
    """Predice varios pares con ``/predict_multiple_rows``.

    Args:
        url: URL base del API.
        registros: Un registro por par.

    Returns:
        Una predicción por par, en el mismo orden.

    Raises:
        ErrorApi: Si el API falla o no devuelve un resultado por par.
    """
    cuerpo = _enviar(url, "/predict_multiple_rows", registros)
    if not isinstance(cuerpo, list) or len(cuerpo) != len(registros):
        raise ErrorApi("El API no devolvió un resultado por cada par.")
    return [_leer_prediccion(fila) for fila in cuerpo]
