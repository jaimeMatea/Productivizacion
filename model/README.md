# Modelo · Uptime Guard

Modelo de Machine Learning que da a cada disco duro de un centro de datos una **puntuación de riesgo** de fallar en los **próximos 30 días**, y la traduce a un semáforo:

| Decisión | Cuándo | Qué hace operaciones |
|---|---|---|
| **Sustituir** | riesgo ≥ 0,55 | Revisarlo primero y cambiarlo si se confirma |
| **Vigilar** | 0,20 ≤ riesgo < 0,55 | Revisarlo y hacer copia de seguridad |
| **OK** | riesgo < 0,20 | Nada |

- **Datos:** [Backblaze Drive Stats](https://www.backblaze.com/cloud-storage/resources/hard-drive-test-data), datos SMART públicos de unos 340.000 discos (enero-marzo de 2026); el modelo se entrenó con una muestra de 25.993 lecturas. No contiene datos personales.
- **Modelo:** Random Forest (300 árboles) dentro de un `Pipeline` de scikit-learn, guardado con `pickle`.
- **Resultados en test:** detecta el 71 % de los fallos con el umbral de vigilar, y el 86 % de las alertas de sustituir son fallos reales.
- **Proyecto completo:** [github.com/Sheilalbgar/uptime-guard](https://github.com/Sheilalbgar/uptime-guard)

## Archivos

```
model/
├── final_model.pkl          el modelo entrenado (9,2 MB)
├── config_modelo.json       variables que usa y umbrales del semáforo
├── valores_tipicos.json     valor típico de cada variable (mediana del train) y valores posibles de las categóricas
├── predecir.py              funciones predecir(), predecir_varios() e info_modelo()
├── ejemplos/                JSON de ejemplo para probar la API
└── README.md
```

## Cómo se usa desde la API

```python
from model.predecir import predecir, predecir_varios, info_modelo

predecir({"fabricante": "Seagate", "smart_5_raw": 192, "smart_197_raw": 10616})
# {"riesgo": 0.769, "decision": "Sustituir", "datos_usados": {...las 17 variables...}}
```

- El modelo se carga **una sola vez**, al importar `model.predecir` (al arrancar Flask).
- **No hace falta mandar las 17 variables:** las que falten se rellenan con su valor típico. Con 2 o 3 datos ya predice.
- Si algo no es válido (variable desconocida, texto donde va un número, número negativo, fabricante que no existe), lanza `ValueError` con un mensaje claro. **En la API hay que capturarlo y devolver un error 400.**
- **Discos imposibles:** también comprueba que los datos tienen sentido entre sí, igual que la app de Uptime Guard. Lo que ha subido un contador (`delta_*`) no puede ser mayor que su valor de hoy; los sectores reasignados nunca bajan, así que `delta7_5` no puede ser mayor que `delta_5`; y un disco nuevo (`disco_nuevo = 1`) no tiene tendencias de 30 días. Si el dato que no cuadra no se ha enviado, se rellena con el mínimo coherente (por ejemplo, con `smart_5_raw = 300` y `delta7_5 = 200`, `delta_5` pasa a 200); si se han enviado los dos, da `ValueError` (error 400).

## Las 17 variables

| Variable | Qué es | Valor típico |
|---|---|---|
| `fabricante` | HGST, Otros, Seagate, TOSHIBA, WDC | Seagate |
| `datacenter` | ams5, iad1, phx1, sac0, sac2, yyz1 | sac2 |
| `capacidad_tb` | Capacidad del disco en TB | 16 |
| `smart_9_raw` | Horas encendido (1 año ≈ 8.760 h) | 30.853 |
| **`smart_5_raw`** | **Sectores reasignados** (daño en la superficie) | 0 |
| **`smart_197_raw`** | **Sectores pendientes** (la variable más importante) | 0 |
| `smart_198_raw` | Sectores que no se pudieron leer | 0 |
| `smart_1_raw` | Errores de lectura | 0 |
| `smart_12_raw` | Veces que se ha encendido | 11 |
| `smart_193_raw` | Ciclos de carga del cabezal | 877 |
| `delta_1`, `delta_5`, `delta_12`, `delta_197` | Cuánto han subido esas lecturas en 30 días | 0 |
| `delta7_5`, `delta7_197` | Cuánto han subido en 7 días | 0 |
| `disco_nuevo` | 1 si el disco no tiene lecturas de hace 30 días | 0 |

Las tres más importantes para el modelo son `smart_197_raw`, la subida de `smart_5_raw` y `smart_5_raw`. Son las que conviene pedir en las rutas sencillas.

## Propuesta de rutas para la API

| Ruta | Ejemplo |
|---|---|
| `GET /health` | Estado de la API y del modelo (`info_modelo()`) |
| `GET /predict/<fabricante>/<int:reasignados>/<int:pendientes>` | `/predict/Seagate/192/10616` |
| `GET /predict?fabricante=Seagate&smart_5_raw=192&smart_197_raw=10616` | Cualquier variable por query |
| `POST /predict` con JSON | Un disco: `model/ejemplos/disco_riesgo.json` · Varios: `{"discos": [...]}` (`model/ejemplos/varios_discos.json`) |

## Versiones (importante para Render)

El modelo se entrenó con **Python 3.14** y **scikit-learn 1.9.1**. En `requirements.txt` hay que poner exactamente:

```
scikit-learn==1.9.1
pandas==3.0.5
numpy==2.5.3
```

Con otra versión de scikit-learn, el `.pkl` puede dar avisos o no cargar.

## Pruebas

```bash
python model/predecir.py      # prueba rápida
python -m pytest              # 21 pruebas en tests/test_modelo.py
```

---

Modelo: **Sheila Albarrán García** · [GitHub](https://github.com/Sheilalbgar)
