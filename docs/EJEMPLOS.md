# Ejemplos de peticiones y respuestas

Todas las respuestas de este documento son **reales**: se han generado ejecutando la API en local con los mismos ejemplos. En Render las respuestas son idénticas; solo cambia la URL.

## Cómo probarlos

Guardad la URL en una variable y copiad los comandos:

```bash
# API desplegada en Render
export API=https://uptime-guard-api.onrender.com   # nuestra API en Render

# o la API en local (python app.py)
export API=http://127.0.0.1:5000
```

- **macOS / Linux / Git Bash:** los comandos funcionan tal cual.
- **Windows PowerShell:** usad `$env:API = "https://..."`, escribid `curl.exe` en lugar de `curl` y `$env:API` en lugar de `$API`. Las peticiones POST con `-d @archivo.json` funcionan igual. Las que llevan el JSON escrito en la línea son más cómodas desde Git Bash o Postman.
- **Navegador:** las rutas GET se pueden abrir directamente.
- **Postman / Thunder Client:** método, URL y, en POST, *Body → raw → JSON*.
- **Todas las rutas de golpe:** `python scripts/probar_api.py $API`.

## Formato de la respuesta de predicción

| Campo | Qué es |
|---|---|
| `riesgo` | Puntuación de riesgo (0 a 1) de que el disco falle en los próximos 30 días |
| `decision` | Semáforo: `Sustituir` (riesgo ≥ 0,55), `Vigilar` (0,20 ≤ riesgo < 0,55) u `OK` (riesgo < 0,20) |
| `datos_usados` | Las 17 variables con las que ha predicho el modelo: las enviadas y las rellenadas con su valor típico |

## 1. Rutas que funcionan (200 OK)

### 1.1 `GET /` · página de inicio

Lo primero que se ve al abrir la URL del servicio: qué hace la API y qué rutas tiene.

En el navegador: `https://uptime-guard-api.onrender.com/`

```bash
curl "$API/"
```

Respuesta: **200 OK**

```json
{
  "api": "Uptime Guard API",
  "descripcion": "Predice el riesgo de que un disco duro falle en los próximos 30 días (modelo de ML con datos públicos de Backblaze)",
  "rutas": {
    "GET /health": "Estado del servicio y datos del modelo",
    "GET /predict/<fabricante>/<reasignados>/<pendientes>": "Parámetros en el path. Ejemplo: /predict/Seagate/192/10616",
    "GET /predict?variable=valor": "Parámetros en la query. Ejemplo: /predict?fabricante=Seagate&reasignados=192&pendientes=10616",
    "POST /predict": "JSON en el cuerpo. Un disco: {\"smart_5_raw\": 192, \"smart_197_raw\": 10616}. Varios: {\"discos\": [{...}, {...}]}"
  }
}
```

### 1.2 `GET /health` · estado del servicio

Indica que la API está viva y devuelve los datos del modelo: variables, umbrales del semáforo y valores posibles de las categóricas. Render la usa como *health check*.

En el navegador: `https://uptime-guard-api.onrender.com/health`

```bash
curl "$API/health"
```

Respuesta: **200 OK**

```json
{
  "status": "ok",
  "modelo": "Uptime Guard · Random Forest (scikit-learn)",
  "predice": "riesgo de que un disco duro falle en los próximos 30 días",
  "variables": [
    "smart_1_raw",
    "smart_5_raw",
    "smart_9_raw",
    "smart_12_raw",
    "smart_193_raw",
    "smart_197_raw",
    "smart_198_raw",
    "delta_1",
    "delta_5",
    "delta_12",
    "delta_197",
    "delta7_5",
    "delta7_197",
    "capacidad_tb",
    "disco_nuevo",
    "fabricante",
    "datacenter"
  ],
  "umbral_vigilar": 0.2,
  "umbral_sustituir": 0.55,
  "fabricantes": [
    "HGST",
    "Otros",
    "Seagate",
    "TOSHIBA",
    "WDC"
  ],
  "datacenters": [
    "ams5",
    "iad1",
    "phx1",
    "sac0",
    "sac2",
    "yyz1"
  ]
}
```

### 1.3 `GET /predict/<fabricante>/<reasignados>/<pendientes>` · parámetros en el path

Disco Seagate con 192 sectores reasignados y 10.616 sectores pendientes. Las otras 14 variables se rellenan con su valor típico (mediana del entrenamiento), que se ve en `datos_usados`.

En el navegador: `https://uptime-guard-api.onrender.com/predict/Seagate/192/10616`

```bash
curl "$API/predict/Seagate/192/10616"
```

Respuesta: **200 OK**

```json
{
  "riesgo": 0.769,
  "decision": "Sustituir",
  "datos_usados": {
    "smart_1_raw": 0.0,
    "smart_5_raw": 192.0,
    "smart_9_raw": 30853.5,
    "smart_12_raw": 11.0,
    "smart_193_raw": 877.5,
    "smart_197_raw": 10616.0,
    "smart_198_raw": 0.0,
    "delta_1": 0.0,
    "delta_5": 0.0,
    "delta_12": 0.0,
    "delta_197": 0.0,
    "delta7_5": 0.0,
    "delta7_197": 0.0,
    "capacidad_tb": 16.000900661248,
    "disco_nuevo": 0.0,
    "fabricante": "Seagate",
    "datacenter": "sac2"
  }
}
```

### 1.4 Mismo endpoint con un disco sano

Sin sectores dañados el riesgo es muy bajo.

```bash
curl "$API/predict/Seagate/0/0"
```

Respuesta: **200 OK**

```json
{
  "riesgo": 0.035,
  "decision": "OK",
  "datos_usados": {
    "smart_1_raw": 0.0,
    "smart_5_raw": 0.0,
    "smart_9_raw": 30853.5,
    "smart_12_raw": 11.0,
    "smart_193_raw": 877.5,
    "smart_197_raw": 0.0,
    "smart_198_raw": 0.0,
    "delta_1": 0.0,
    "delta_5": 0.0,
    "delta_12": 0.0,
    "delta_197": 0.0,
    "delta7_5": 0.0,
    "delta7_197": 0.0,
    "capacidad_tb": 16.000900661248,
    "disco_nuevo": 0.0,
    "fabricante": "Seagate",
    "datacenter": "sac2"
  }
}
```

### 1.5 `GET /predict?...` · parámetros en la query (alias cortos)

La misma predicción que en 1.3, pero con query parameters. `reasignados` y `pendientes` son alias de `smart_5_raw` y `smart_197_raw`.

En el navegador: `https://uptime-guard-api.onrender.com/predict?fabricante=Seagate&reasignados=192&pendientes=10616`

```bash
curl "$API/predict?fabricante=Seagate&reasignados=192&pendientes=10616"
```

Respuesta: **200 OK**

```json
{
  "riesgo": 0.769,
  "decision": "Sustituir",
  "datos_usados": {
    "smart_1_raw": 0.0,
    "smart_5_raw": 192.0,
    "smart_9_raw": 30853.5,
    "smart_12_raw": 11.0,
    "smart_193_raw": 877.5,
    "smart_197_raw": 10616.0,
    "smart_198_raw": 0.0,
    "delta_1": 0.0,
    "delta_5": 0.0,
    "delta_12": 0.0,
    "delta_197": 0.0,
    "delta7_5": 0.0,
    "delta7_197": 0.0,
    "capacidad_tb": 16.000900661248,
    "disco_nuevo": 0.0,
    "fabricante": "Seagate",
    "datacenter": "sac2"
  }
}
```

### 1.6 `GET /predict?...` · cualquier variable del modelo

En la query se puede mandar cualquiera de las 17 variables por su nombre. Aquí un disco WDC del datacenter `phx1` con 40 sectores pendientes: el semáforo da **Vigilar** (riesgo intermedio).

```bash
curl "$API/predict?fabricante=WDC&smart_197_raw=40&datacenter=phx1"
```

Respuesta: **200 OK**

```json
{
  "riesgo": 0.45,
  "decision": "Vigilar",
  "datos_usados": {
    "smart_1_raw": 0.0,
    "smart_5_raw": 0.0,
    "smart_9_raw": 30853.5,
    "smart_12_raw": 11.0,
    "smart_193_raw": 877.5,
    "smart_197_raw": 40.0,
    "smart_198_raw": 0.0,
    "delta_1": 0.0,
    "delta_5": 0.0,
    "delta_12": 0.0,
    "delta_197": 0.0,
    "delta7_5": 0.0,
    "delta7_197": 0.0,
    "capacidad_tb": 16.000900661248,
    "disco_nuevo": 0.0,
    "fabricante": "WDC",
    "datacenter": "phx1"
  }
}
```

### 1.7 `POST /predict` · un disco en el cuerpo (JSON)

Se envía el contenido de `model/ejemplos/disco_riesgo.json`. Hace falta la cabecera `Content-Type: application/json`.

Cuerpo enviado:

```json
{
  "fabricante": "Seagate",
  "datacenter": "sac2",
  "smart_5_raw": 192,
  "smart_197_raw": 10616,
  "delta7_197": 6736
}
```

```bash
curl -X POST "$API/predict" \
     -H "Content-Type: application/json" \
     -d @model/ejemplos/disco_riesgo.json
```

Respuesta: **200 OK**

```json
{
  "riesgo": 0.826,
  "decision": "Sustituir",
  "datos_usados": {
    "smart_1_raw": 0.0,
    "smart_5_raw": 192.0,
    "smart_9_raw": 30853.5,
    "smart_12_raw": 11.0,
    "smart_193_raw": 877.5,
    "smart_197_raw": 10616.0,
    "smart_198_raw": 0.0,
    "delta_1": 0.0,
    "delta_5": 0.0,
    "delta_12": 0.0,
    "delta_197": 0.0,
    "delta7_5": 0.0,
    "delta7_197": 6736.0,
    "capacidad_tb": 16.000900661248,
    "disco_nuevo": 0.0,
    "fabricante": "Seagate",
    "datacenter": "sac2"
  }
}
```

### 1.8 `POST /predict` · disco sano

Contenido de `model/ejemplos/disco_sano.json`:

```json
{
  "fabricante": "Seagate",
  "datacenter": "sac2",
  "capacidad_tb": 16,
  "smart_9_raw": 30000,
  "smart_5_raw": 0,
  "smart_197_raw": 0
}
```

```bash
curl -X POST "$API/predict" \
     -H "Content-Type: application/json" \
     -d @model/ejemplos/disco_sano.json
```

Respuesta: **200 OK**

```json
{
  "riesgo": 0.035,
  "decision": "OK",
  "datos_usados": {
    "smart_1_raw": 0.0,
    "smart_5_raw": 0.0,
    "smart_9_raw": 30000.0,
    "smart_12_raw": 11.0,
    "smart_193_raw": 877.5,
    "smart_197_raw": 0.0,
    "smart_198_raw": 0.0,
    "delta_1": 0.0,
    "delta_5": 0.0,
    "delta_12": 0.0,
    "delta_197": 0.0,
    "delta7_5": 0.0,
    "delta7_197": 0.0,
    "capacidad_tb": 16.0,
    "disco_nuevo": 0.0,
    "fabricante": "Seagate",
    "datacenter": "sac2"
  }
}
```

### 1.9 `POST /predict` · varios discos a la vez

Con la clave `discos` se predicen hasta 1.000 discos en una sola petición (`model/ejemplos/varios_discos.json`, 5 discos reales con fallos).

```bash
curl -X POST "$API/predict" \
     -H "Content-Type: application/json" \
     -d @model/ejemplos/varios_discos.json
```

Respuesta: **200 OK** (`datos_usados` recortado a partir del segundo disco)

```json
{
  "n_discos": 5,
  "resultados": [
    {
      "riesgo": 0.975,
      "decision": "Sustituir",
      "datos_usados": {
        "smart_1_raw": 364776.0,
        "smart_5_raw": 192.0,
        "smart_9_raw": 45515.0,
        "smart_12_raw": 29.0,
        "smart_193_raw": 2804.0,
        "smart_197_raw": 10616.0,
        "smart_198_raw": 10616.0,
        "delta_1": 0.0,
        "delta_5": 16.0,
        "delta_12": 0.0,
        "delta_197": 8624.0,
        "delta7_5": 16.0,
        "delta7_197": 6736.0,
        "capacidad_tb": 14.001,
        "disco_nuevo": 0.0,
        "fabricante": "Seagate",
        "datacenter": "sac2"
      }
    },
    {
      "riesgo": 0.992,
      "decision": "Sustituir",
      "datos_usados": "{ ... 17 variables ... }"
    },
    {
      "riesgo": 0.954,
      "decision": "Sustituir",
      "datos_usados": "{ ... 17 variables ... }"
    },
    {
      "riesgo": 0.958,
      "decision": "Sustituir",
      "datos_usados": "{ ... 17 variables ... }"
    },
    {
      "riesgo": 0.967,
      "decision": "Sustituir",
      "datos_usados": "{ ... 17 variables ... }"
    }
  ]
}
```

## 2. Errores controlados

Todas las respuestas de error son JSON con un mensaje que explica qué ha fallado.

### 2.1 Fabricante que no existe · 400

```bash
curl "$API/predict/Apple/120/40"
```

Respuesta: **400 BAD REQUEST**

```json
{
  "error": "Valor no válido para fabricante: Apple. Valores posibles: HGST, Otros, Seagate, TOSHIBA, WDC"
}
```

### 2.2 Texto donde va un número · 400

```bash
curl "$API/predict?reasignados=mucho"
```

Respuesta: **400 BAD REQUEST**

```json
{
  "error": "La variable smart_5_raw debe ser un número y ha llegado: mucho"
}
```

### 2.3 Parámetro desconocido en la query · 400

Antes se ignoraba sin avisar; ahora se rechaza.

```bash
curl "$API/predict?color=rojo"
```

Respuesta: **400 BAD REQUEST**

```json
{
  "error": "Variables desconocidas: color. Las válidas son: smart_1_raw, smart_5_raw, smart_9_raw, smart_12_raw, smart_193_raw, smart_197_raw, smart_198_raw, delta_1, delta_5, delta_12, delta_197, delta7_5, delta7_197, capacidad_tb, disco_nuevo, fabricante, datacenter"
}
```

### 2.4 Número negativo · 400

```bash
curl "$API/predict?smart_197_raw=-5"
```

Respuesta: **400 BAD REQUEST**

```json
{
  "error": "La variable smart_197_raw no puede ser negativa"
}
```

### 2.5 Datos incoherentes · 400

900 sectores reasignados nuevos en 7 días con 0 sectores reasignados hoy es imposible.

```bash
curl -X POST "$API/predict" \
     -H "Content-Type: application/json" \
     -d '{"smart_5_raw": 0, "delta7_5": 900}'
```

Respuesta: **400 BAD REQUEST**

```json
{
  "error": "Datos incoherentes: delta_5 (900.0) no puede ser mayor que smart_5_raw (0.0), porque es lo que ha subido ese contador"
}
```

### 2.6 Lote con un disco incorrecto · 400

El mensaje indica qué disco de la lista falla (se empieza a contar en 0).

```bash
curl -X POST "$API/predict" \
     -H "Content-Type: application/json" \
     -d '{"discos": [{"smart_5_raw": 1}, {"fabricante": "Apple"}]}'
```

Respuesta: **400 BAD REQUEST**

```json
{
  "error": "Disco 1: Valor no válido para fabricante: Apple. Valores posibles: HGST, Otros, Seagate, TOSHIBA, WDC"
}
```

### 2.7 POST sin cabecera JSON · 400

```bash
curl -X POST "$API/predict" -d "hola"
```

Respuesta: **400 BAD REQUEST**

```json
{
  "error": "El contenido debe ser JSON (cabecera Content-Type: application/json)"
}
```

### 2.8 JSON mal formado · 400

```bash
curl -X POST "$API/predict" \
     -H "Content-Type: application/json" \
     -d '{esto no es json'
```

Respuesta: **400 BAD REQUEST**

```json
{
  "error": "El cuerpo debe contener un JSON válido"
}
```

### 2.9 Número no entero en el path · 404

La ruta del path solo acepta enteros mayores o iguales que 0 (`<int:...>`), así que Flask no encuentra la ruta.

```bash
curl "$API/predict/Seagate/abc/40"
```

Respuesta: **404 NOT FOUND**

```json
{
  "error": "Ruta no encontrada. Abre GET / para ver las rutas disponibles. En /predict/<fabricante>/<reasignados>/<pendientes> los dos números deben ser enteros mayores o iguales que 0.",
  "codigo": 404
}
```

### 2.10 Ruta que no existe · 404

```bash
curl "$API/no-existe"
```

Respuesta: **404 NOT FOUND**

```json
{
  "error": "Ruta no encontrada. Abre GET / para ver las rutas disponibles. En /predict/<fabricante>/<reasignados>/<pendientes> los dos números deben ser enteros mayores o iguales que 0.",
  "codigo": 404
}
```

### 2.11 Método no permitido · 405

`/predict` solo acepta GET y POST. La respuesta incluye la cabecera `Allow` con los métodos permitidos (GET, POST, HEAD, OPTIONS).

```bash
curl -i -X DELETE "$API/predict"
```

Respuesta: **405 METHOD NOT ALLOWED**

```json
{
  "error": "Método HTTP no permitido en esta ruta. Abre GET / para ver qué método usa cada ruta.",
  "codigo": 405
}
```
