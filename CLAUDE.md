# predict_future_sales_webapp

Web app Streamlit para que un equipo de negocio analice las ventas de 1C Company y estime ventas mensuales con el API. Es la fase 3 del proyecto del curso Product Development (Universidad Galileo).

**Al iniciar una sesión, lee primero `CONTINUAR_SESION.md`.** Tiene el estado, las decisiones del usuario y los pendientes. Este archivo solo tiene el contexto que no cambia.

## Relación con los otros repos

Están en la misma carpeta (`Proyecto/`) y son independientes:

| Carpeta | Qué es | GitHub |
|---|---|---|
| `../future-sales` | Investigación: EDA, pipeline, entrenamiento | `robfarfan/future-sales-rf-pd-2026` |
| `../predict_future_sales_api` | API FastAPI | `robfarfan/predict_future_sales_api` |
| `predict_future_sales_webapp` (este) | Web app Streamlit | `robfarfan/predict_future_sales_webapp` |

- No importa código de los otros repos ni carga el modelo: usa el API por HTTP.
- `data/` se genera con `scripts/generar_datos.py` desde `../future-sales/data`. Su limpieza repite la de `future_sales/dataset.py`.
- `services/historial.py` repite la definición de los lags de `GeneradorLags`. Si cambian allá, deben cambiar aquí.

## Entorno

- Conda `env_future_sales_webapp`, Python 3.11, instalado con `pip install -r requirements.txt`: `C:\Users\rfarfan\AppData\Local\anaconda3\envs\env_future_sales_webapp\python.exe`.

## Comandos (desde la raíz)

```bash
streamlit run app.py                 # http://localhost:8501
pytest
pycodestyle --max-line-length=79 app.py core services components views scripts tests
```

## Reglas

- **Capas (consigna):** `views/` arma la pantalla, `components/` dibuja piezas, `services/` obtiene datos sin dibujar y `core/` guarda la configuración.
- Al cambiar `components/`, `services/` o `config.toml`, reinicia el servidor: en OneDrive no siempre detecta los cambios.
- **Preguntar, no asumir**, con opciones y una recomendación.
- **Código:** en español, PEP 8 a 79 columnas, type hints, docstrings estilo Google, loguru y pytest.
- **Git:** commit y push solo cuando el usuario lo pida, mostrando el mensaje; sin línea de atribución; rutas explícitas en `git add`; título corto y viñetas. No hay `gh`.
- **Traspaso:** al cerrar cada avance, actualiza `CONTINUAR_SESION.md`.
