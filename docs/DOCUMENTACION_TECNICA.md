# Documentación técnica (resumen)

## 1. Qué es

**Uptime Guard API** es un servicio REST en Flask que recibe las lecturas SMART de un disco duro y devuelve una puntuación de riesgo (de 0 a 1) de que falle en los próximos 30 días, junto con una decisión para el equipo de operaciones (`Sustituir`, `Vigilar` u `OK`). Está desplegado en Render, en el plan gratuito: <https://uptime-guard-api.onrender.com>.

## 2. Arquitectura

```
 Cliente (navegador, curl, Postman, frontend Streamlit, scripts/probar_api.py)
        │  HTTPS
        ▼
 Render (Web Service, plan free, Frankfurt)
        │  gunicorn app:app  (1 worker, 2 hilos)
        ▼
 app.py  ── Flask: rutas, lectura de path/query/JSON, errores en JSON
        │  predecir(datos) / predecir_varios(lista)
        ▼
 model/predecir.py ── validar → completar con valores típicos → comprobar coherencia
        │  MODELO.predict_proba(DataFrame)        (cargado una sola vez al arrancar)
        ▼
 model/final_model.pkl ── Pipeline de scikit-learn (preprocesado + Random Forest)
```

**Decisión clave:** el modelo se carga **una sola vez**, al importar `model.predecir` cuando arranca la aplicación, y queda en memoria para todas las peticiones. Cargarlo en cada petición añadiría segundos de latencia.

## 3. Tecnologías

| Componente | Versión |
|---|---|
| Python | 3.14 (`.python-version`) |
| Flask / Werkzeug | 3.1.3 / 3.1.9 |
| scikit-learn | 1.9.1 (la misma con la que se entrenó y guardó el modelo) |
| pandas / numpy | 3.0.5 / 2.5.3 |
| gunicorn | 27.0.1 (servidor WSGI en producción) |
| pytest | 9.2.0 |

## 4. Modelo

- **Datos:** Backblaze Drive Stats, unos 340.000 discos (enero-marzo de 2026); el modelo se entrenó con una muestra de 25.993 lecturas. Son datos públicos de telemetría de discos, sin datos personales.
- **Algoritmo:** Random Forest de 300 árboles dentro de un `Pipeline` de scikit-learn, guardado con `pickle` (9,2 MB).
- **Entrada:** 17 variables. 15 numéricas (contadores SMART como sectores reasignados `smart_5_raw` y pendientes `smart_197_raw`, horas encendido, ciclos de carga y sus subidas en 7 y 30 días) y 2 categóricas (`fabricante`, `datacenter`).
- **Salida:** puntuación de riesgo (0 a 1) de fallo en 30 días, traducida a semáforo: **Sustituir** si el riesgo es ≥ 0,55, **Vigilar** si está entre 0,20 y 0,55, y **OK** si es < 0,20.
- **Resultados en test:** con el umbral de vigilar detecta el 71 % de los fallos, y el 86 % de las alertas de sustituir son fallos reales.
- **Variables que faltan:** se rellenan con su valor típico (mediana del conjunto de entrenamiento), así que con 2 o 3 datos ya se puede predecir. La respuesta incluye `datos_usados` para que se vea exactamente con qué valores se ha predicho.

Más detalle en [`model/README.md`](../model/README.md).

## 5. Endpoints

| Método | Ruta | Entrada | Respuesta 200 |
|---|---|---|---|
| GET | `/` | – | Nombre, descripción y lista de rutas |
| GET | `/health` | – | `status: ok` + variables, umbrales y categorías válidas del modelo |
| GET | `/predict/<fabricante>/<int:reasignados>/<int:pendientes>` | Path: fabricante y dos enteros ≥ 0 | `{riesgo, decision, datos_usados}` |
| GET | `/predict` | Query: cualquiera de las 17 variables. Alias: `reasignados` = `smart_5_raw`, `pendientes` = `smart_197_raw` | `{riesgo, decision, datos_usados}` |
| POST | `/predict` | JSON: un disco `{...}` o un lote `{"discos": [...]}` (máx. 1.000) | Un disco: `{riesgo, decision, datos_usados}` · Lote: `{n_discos, resultados: [...]}` |

Ejemplos completos con respuestas reales: [`EJEMPLOS.md`](EJEMPLOS.md).

## 6. Validación y manejo de errores

La validación está en `model/predecir.py` (`completar()` y `comprobar_coherencia()`): lanza `ValueError` con un mensaje claro, y `app.py` la convierte en una respuesta **400**. Los errores del propio Flask se devuelven también en JSON mediante `@app.errorhandler`.

| Código | Cuándo | Ejemplo de mensaje |
|---|---|---|
| 400 | Variable desconocida | `Variables desconocidas: color. Las válidas son: ...` |
| 400 | Texto donde va un número, número negativo, NaN o infinito | `La variable smart_5_raw debe ser un número y ha llegado: mucho` |
| 400 | Categoría que no existe | `Valor no válido para fabricante: Apple. Valores posibles: ...` |
| 400 | Datos incoherentes entre sí (p. ej. subida en 7 días mayor que el valor actual) | `Datos incoherentes: delta_5 (900.0) no puede ser mayor que smart_5_raw (0.0)...` |
| 400 | POST sin `Content-Type: application/json` o con JSON mal formado | `El cuerpo debe contener un JSON válido` |
| 400 | Lote con un disco incorrecto | `Disco 1: Valor no válido para fabricante: Apple...` |
| 404 | Ruta inexistente o número no entero en el path | `Ruta no encontrada. Abre GET / para ver las rutas disponibles...` |
| 405 | Método no permitido (p. ej. `DELETE /predict`) | `Método HTTP no permitido en esta ruta...` (con cabecera `Allow`) |
| 500 | Cualquier error inesperado | `Error interno del servidor`: se registra en los logs de Render sin enseñar detalles internos al cliente |

## 7. Pruebas

40 pruebas con `pytest` (`python -m pytest`):

- `tests/test_modelo.py` (21): predicción con y sin datos, lotes, valores no válidos, discos imposibles, relleno coherente, valores no finitos y umbrales del semáforo.
- `tests/test_app.py` (19): las cuatro formas de predecir, `/` y `/health`, errores 400/404/405/500 en JSON, alias y nombres completos en la query y lotes por POST.

Además, `scripts/probar_api.py <URL>` prueba las rutas contra la API desplegada.

## 8. Despliegue

| Parámetro | Valor |
|---|---|
| Plataforma | Render · Web Service · plan **Free** (0,1 CPU, 512 MB RAM) · región Frankfurt · cuenta de Alejandra |
| Origen del código | Repositorio público `https://github.com/jaimeMatea/Productivizacion`, rama `main` (opción *Public Git Repository*) |
| Build | `pip install -r requirements.txt` |
| Start | `gunicorn app:app --bind 0.0.0.0:$PORT --workers 1 --threads 2 --timeout 120` |
| Python | `.python-version` → 3.14 (también la versión por defecto de Render para servicios nuevos) |
| Health check | `/health` |
| Nuevas versiones | A mano tras cada merge en `main`: **Manual Deploy → Deploy latest commit** (un repositorio público sin GitHub conectado no lanza *auto-deploy*) |
| Configuración como código | `render.yaml`: la misma configuración, por si se crea el servicio como Blueprint |

Memoria: cada proceso de gunicorn con el modelo cargado ocupa unos 180 MB, por eso se usa 1 worker con 2 hilos dentro del límite de 512 MB.

## 9. Limitaciones y mejoras posibles

- **Arranque en frío:** el plan gratuito se duerme tras 15 minutos sin tráfico y tarda alrededor de un minuto en despertar.
- **Sin autenticación ni límite de peticiones:** aceptable para una demo con datos públicos, pero no para producción. Se podría añadir una API key y *rate limiting*.
- **Valores típicos:** si solo se envían 2 o 3 variables, el resto se asume "normal", así que el riesgo puede infravalorarse en discos con otros síntomas.
- **Mejoras:** contenedor Docker para fijar todo el entorno, documentación OpenAPI/Swagger, registro de peticiones para monitorizar la deriva del modelo y CI con GitHub Actions que ejecute `pytest` en cada pull request.
