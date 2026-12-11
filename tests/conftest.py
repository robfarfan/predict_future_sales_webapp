"""Datos sintéticos y API simulada para las pruebas."""

from typing import Any

import pandas as pd
import pytest
import requests
import streamlit as st

from services.data import Datos

UUID = "d52a0ebc-db86-4a21-85a2-a0028d111b5d"
FECHA = "2026-12-04 20:10:36"


@pytest.fixture
def datos() -> Datos:
    """Dos tiendas, dos categorías y tres productos."""
    ventas = pd.DataFrame(
        [  # mes, tienda, producto, unidades, ingresos, categoría
            (0, 5, 10, 4, 400.0, 1),
            (1, 5, 10, 6, 660.0, 1),
            (1, 6, 10, 2, 180.0, 1),
            (1, 5, 20, 1, 50.0, 2),
            (3, 5, 10, -2, -200.0, 1),
            (3, 6, 20, 9, 450.0, 2),
            (12, 5, 10, 8, 800.0, 1),
        ],
        columns=["date_block_num", "shop_id", "item_id", "unidades",
                 "ingresos", "item_category_id"],
    )
    precios = pd.DataFrame({"date_block_num": [0, 1, 3, 12],
                            "item_id": [10, 10, 10, 10],
                            "precio": [100.0, 110.0, 105.0, 100.0]})
    tiendas = pd.DataFrame(
        {"shop_name": ["А", "Б"], "shop_name_es": ["Uno", "Dos"],
         "etiqueta": ["5 · Uno", "6 · Dos"],
         "etiqueta_completa": ["5 · Uno (А)", "6 · Dos (Б)"]},
        index=[5, 6])
    productos = pd.DataFrame(
        {"item_category_id": [1, 2, 2],
         "etiqueta": ["10 · X", "20 · Y", "30 · Z"]}, index=[10, 20, 30])
    return Datos(ventas, precios, tiendas,
                 pd.Series({1: "Juegos", 2: "Cine"}), productos)


class RespuestaFalsa:
    """Respuesta mínima de ``requests``."""

    def __init__(self, cuerpo: Any, codigo: int = 200) -> None:
        self.cuerpo, self.status_code = cuerpo, codigo
        self.ok = codigo < 400

    def json(self) -> Any:
        """Devuelve el cuerpo, o falla si no es JSON."""
        if isinstance(self.cuerpo, Exception):
            raise self.cuerpo
        return self.cuerpo


class ApiFalsa:
    """API simulada: guarda lo enviado y responde lo configurado."""

    def __init__(self) -> None:
        self.enviado: Any = None
        self.fallo: Exception | None = None
        self.respuesta: RespuestaFalsa | None = None

    def get(self, url: str, timeout: float) -> RespuestaFalsa:
        """Simula ``/health``."""
        if self.fallo:
            raise self.fallo
        return RespuestaFalsa({"modelo_cargado": True})

    def post(self, url: str, json: Any, timeout: float) -> RespuestaFalsa:
        """Simula los endpoints de predicción."""
        if self.fallo:
            raise self.fallo
        self.enviado = json
        if self.respuesta:
            return self.respuesta
        fila = {"uuid": UUID, "item_cnt_month": 2.37, "timestamp": FECHA}
        if isinstance(json, list):
            return RespuestaFalsa([fila | {"error": None} for _ in json])
        return RespuestaFalsa(fila)


@pytest.fixture
def api(monkeypatch: pytest.MonkeyPatch) -> ApiFalsa:
    """Reemplaza las llamadas HTTP por la API simulada."""
    falsa = ApiFalsa()
    monkeypatch.setattr(requests, "get", falsa.get)
    monkeypatch.setattr(requests, "post", falsa.post)
    st.cache_data.clear()
    return falsa
