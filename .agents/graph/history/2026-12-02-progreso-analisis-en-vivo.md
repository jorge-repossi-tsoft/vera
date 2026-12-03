# Progreso de análisis en vivo

Se incorporó una bitácora observable para que una corrida no parezca colgada.

- `dashboard/api.py` conserva en cada job la fase, porcentaje, etapa actual, mensaje y hasta 30 eventos.
- `dashboard/deep_analysis.py` emite eventos en estructura, lectura, mapa del programa, seguridad, calidad, verificaciones y completado.
- `dashboard/frontend/src/App.tsx` consulta el job cada 500 ms y muestra progreso, contador y últimos eventos dentro del modal.
- `dashboard/frontend/src/styles.css` agrega el estado visual de progreso, log desplazable y pulso de actividad.

La bitácora informa operaciones y conteos agregados; no expone el contenido de los archivos analizados.
