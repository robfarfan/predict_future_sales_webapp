# Web app: estado y próximos pasos

> Léelo al inicio de cada sesión y actualízalo al cerrar cada avance.

## Estado actual

- ✅ Dashboard y Predicción (una y varias combinaciones), según la consigna (`../Prompt Proyecto Fase 3 API WebApp Predict_Future Sales.docx`).
- ✅ 46 pruebas (servicios y vistas con `AppTest` y un API simulado).
- ✅ Los KPIs coinciden con el EDA: 3,646,029 unidades y 3,398.6 M de rublos.
- ✅ El historial que calcula la app da la misma predicción que el del modelo en 503 combinaciones.
- ✅ Evidencia en `docs/capturas/`, con el API real y los dos temas.

## Decisiones

| Tema | Decisión |
|---|---|
| Identidad (usuario) | Dorado y negro de la Universidad Galileo, con su logo; temas claro y oscuro |
| Nombres (usuario) | Tiendas: ID, español y ruso. Productos: ID y ruso. Categorías en español |
| Nombre del repo (usuario) | `predict_future_sales_webapp`, público |
| Historial | Se calcula al elegir tienda, producto y mes; editable |
| Meses a predecir | 12 a 34 (enero 2014 a noviembre 2015): el modelo necesita un año de historial |
| Secciones | Contraídas al inicio, con un resumen de lo que se va a predecir (preferencia del usuario en House Pricing) |
| Datos | `st.cache_resource` para las 1.6 M de filas de solo lectura; `st.cache_data` para lo filtrado |

El resto está en "Decisiones de diseño" del README.

## Limitación conocida

- En la matriz, Streamlit oculta las flechas de los campos numéricos porque las columnas son angostas. Con el campo enfocado, las flechas del teclado funcionan.

## Pendientes

- Ninguno de la consigna. Ideas: descargar las predicciones en CSV, cargar pares desde un archivo.
