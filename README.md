# Predict Future Sales Web App

Web app con [Streamlit](https://streamlit.io/) para el equipo de negocio de una cadena de tiendas (1C Company, datos de Kaggle). Tiene dos secciones:

- **Dashboard:** analítica de las ventas de enero de 2013 a octubre de 2015. Funciona sin el API.
- **Predicción:** estima las unidades que venderá un producto en una tienda durante un mes, para una o varias combinaciones. Necesita el API corriendo.

La web app **no carga el modelo**: lo usa a través del [API de predicción](https://github.com/robfarfan/predict_future_sales_api).

| Dashboard | Predicción |
|---|---|
| ![Dashboard](docs/capturas/dashboard_inicio_claro.png) | ![Resultado](docs/capturas/modal_una_claro.png) |

## Levantar la web app

Requiere **Python 3.11**.

```bash
git clone https://github.com/robfarfan/predict_future_sales_webapp.git
cd predict_future_sales_webapp

conda create -n env_future_sales_webapp python=3.11 -y
conda activate env_future_sales_webapp

pip install -r requirements.txt
streamlit run app.py                 # http://localhost:8501
```

Para la sección Predicción, levanta el API en otra terminal (instrucciones en su README):

```bash
cd predict_future_sales_api
uvicorn app.main:app                 # http://127.0.0.1:8000
```

La URL del API se cambia con la variable de entorno `SALES_API_URL`; por defecto es `http://127.0.0.1:8000`.

Los temas claro y oscuro siguen el modo del sistema operativo. También se cambian en **⋮ → Settings**.

## Evidencia de funcionamiento

Capturas de la web app corriendo junto con el [API](https://github.com/robfarfan/predict_future_sales_api). Las predicciones de los modales las respondió el API.

**Dashboard.** KPIs, filtros y gráficas de las ventas históricas.

![Dashboard](docs/capturas/dashboard_claro.png)

**Predicción de una combinación.** Se elige la tienda, el producto y el mes; el historial y el precio se calculan de los datos y se pueden editar.

![Predicción de una combinación](docs/capturas/prediccion_una_claro.png)

**Resultado de una combinación.** Unidades estimadas, el par consultado, la fecha y hora y el `uuid` que devuelve el API.

![Modal de una combinación](docs/capturas/modal_una_claro.png)

**Predicción de varias combinaciones.** Una columna por par (hasta 8), con los botones − y + para quitar o agregar.

![Predicción de varias combinaciones](docs/capturas/prediccion_varias_claro.png)

**Resultado de varias combinaciones.** Una fila por par, en una sola llamada por lote al API.

![Modal de varias combinaciones](docs/capturas/modal_varias_claro.png)

Las mismas pantallas en tema oscuro, y el dashboard filtrado, están en [`docs/capturas/`](docs/capturas/).

## Datos

`sales_train.csv` (~95 MB) no se sube al repositorio. `data/` tiene una versión agregada de 6.8 MB:

| Archivo | Contenido |
|---|---|
| `ventas_mensuales.parquet` | Unidades e ingresos por mes, tienda y producto |
| `precios_mensuales.parquet` | Precio medio por mes y producto |
| `productos.parquet` | Nombre original y categoría de cada producto |
| `tiendas.csv`, `categorias.csv` | Nombres en español y originales |

Se generan con `python scripts/generar_datos.py <carpeta data del proyecto de investigación>`, con la misma limpieza que usó el modelo. Solo hace falta repetirlo si cambian los datos.

## Decisiones de diseño

- **El historial se calcula solo.** El modelo usa las ventas de meses anteriores. Al elegir la tienda, el producto y el mes, la app las calcula desde el histórico y las deja en los controles. El usuario puede cambiarlas para explorar escenarios. Se comprobó con 503 combinaciones que dan la misma predicción que el cálculo interno del modelo.
- **"No disponible"** se envía como `null`. En el formulario es una casilla debajo de cada slider; en los campos numéricos y en la matriz es dejar el campo vacío. Aparece marcado solo cuando el dato no existe, por ejemplo el precio de un producto nuevo.
- **Rango de los sliders:** del 0 al valor más alto observado. En las ventas del producto y en el precio, el límite es el percentil 99.9, porque unos pocos casos extremos harían el control inmanejable. Si el historial real lo supera, el slider se amplía.
- **Combinación inicial:** la tienda y la categoría con más registros y su producto más vigente. No se usa el producto más frecuente de toda la cadena porque es una bolsa de compras.
- **Coherencia:** el API no revisa la coherencia entre columnas, así que lo hace la app. Los productos se acotan por categoría, los meses a los que el modelo puede predecir, y el botón se desactiva con una explicación si el historial editado es imposible (por ejemplo, vender más en la tienda que en toda la cadena).
- **Máximo de 20 unidades:** el modelo se entrenó con ventas recortadas a [0, 20]. Los resultados lo aclaran.
- **Heatmap:** el color usa la raíz cuadrada de las unidades, para distinguir también a las tiendas pequeñas. La leyenda y el detalle muestran las unidades reales.

## Estructura

```
app.py                    <- entrada: configuración, menú y vista activa
.streamlit/config.toml    <- temas claro y oscuro
core/config.py            <- rutas, URL del API, menú y nombres en español
services/                 <- datos; no dibujan
├── data.py               <- carga con caché, filtros y agregaciones
├── historial.py          <- variables del modelo, su cálculo y su coherencia
└── api.py                <- cliente HTTP y manejo de errores
components/               <- piezas reutilizables
├── menu.py, filtros.py, kpis.py, graficas.py, tema.py
└── par.py, formulario.py, matriz.py, resultados.py
views/                    <- arman la pantalla (dashboard.py, prediccion.py)
data/                     <- datos agregados
scripts/generar_datos.py  <- genera data/
docs/capturas/            <- evidencia de la app funcionando con el API
tests/                    <- pytest y AppTest
```

## Errores que muestra

| Situación | Mensaje |
|---|---|
| El API no está corriendo | "El API no está corriendo en …" |
| Tardó demasiado | "El API tardó más de 30 segundos en responder" |
| Rechazó los datos (422) | "El API rechazó los datos: …", con la causa |
| Falló el modelo (500) o no cargó (503) | Un mensaje propio para cada caso |

## Pruebas

```bash
pytest
pycodestyle --max-line-length=79 app.py core services components views scripts tests
```
