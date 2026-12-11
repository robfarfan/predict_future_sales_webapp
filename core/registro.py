"""Configuración de loguru, una sola vez por proceso."""

from loguru import logger

from core.config import RUTA_LOG

_ESTADO = {"configurado": False}


def configurar_logging() -> None:
    """Agrega el archivo de log.

    Streamlit vuelve a ejecutar ``app.py`` en cada interacción; el
    indicador evita repetir las líneas del log.
    """
    if not _ESTADO["configurado"]:
        RUTA_LOG.parent.mkdir(exist_ok=True)
        logger.add(RUTA_LOG, level="INFO", rotation="5 MB", retention=3,
                   encoding="utf-8")
        _ESTADO["configurado"] = True
