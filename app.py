# Importo las librerias necesarias
from flask import Flask, jsonify, request
from werkzeug.exceptions import HTTPException
from model.predecir import info_modelo, predecir, predecir_varios

# Al importar model.predecir se carga el modelo UNA sola vez (al arrancar la app), no en cada petición.
app = Flask(__name__)

# Las respuestas JSON salen en el orden en que las escribimos (riesgo, decision, datos_usados)
# y con las tildes legibles ("válido" en lugar de "válido").
app.json.sort_keys = False
app.json.ensure_ascii = False
<<<<<<< Updated upstream
=======
app.json.sort_keys = False
app.json.ensure_ascii = False
>>>>>>> Stashed changes
app.json.mimetype = "application/json; charset=utf-8"

# Nombres cortos que aceptamos en la query además de los nombres de las variables del modelo.
ALIAS_QUERY = {"reasignados": "smart_5_raw", "pendientes": "smart_197_raw"}


# Página de inicio: es lo primero que se ve al abrir la URL de Render, así que explica qué rutas hay.
@app.route("/", methods=["GET"])
def inicio():
    return jsonify({
        "api": "Uptime Guard API",
        "descripcion": "Predice el riesgo de que un disco duro falle en los próximos 30 días (modelo de ML con datos públicos de Backblaze)",
        "rutas": {
            "GET /health": "Estado del servicio y datos del modelo",
            "GET /predict/<fabricante>/<reasignados>/<pendientes>": "Parámetros en el path. Ejemplo: /predict/Seagate/192/10616",
            "GET /predict?variable=valor": "Parámetros en la query. Ejemplo: /predict?fabricante=Seagate&reasignados=192&pendientes=10616",
            "POST /predict": "JSON en el cuerpo. Un disco: {\"smart_5_raw\": 192, \"smart_197_raw\": 10616}. Varios: {\"discos\": [{...}, {...}]}"
        }
    })


# Health comprueba que la API esta "viva" y devuelve la información del modelo.
@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", **info_modelo()})


# Recibe fabricante, sectores reasignados y pendientes por la URL (int: solo acepta enteros),
# los mete en un diccionario con los nombres de variables del modelo y devuelve riesgo y decisión.
@app.route("/predict/<fabricante>/<int:reasignados>/<int:pendientes>", methods=["GET"])
def predict(fabricante, reasignados, pendientes):
    try:
        return jsonify(predecir({"fabricante": fabricante, "smart_5_raw": reasignados, "smart_197_raw": pendientes}))
    except ValueError as error:  # predecir() lanza ValueError si un valor no es válido (ej. un fabricante que no existe)
        return jsonify({"error": str(error)}), 400  # 400 = El cliente mandó algo mal.


# Recibe los datos del disco mediante Query Parameters (GET), por ejemplo:
#   /predict?fabricante=Seagate&reasignados=192&pendientes=10616
#   /predict?fabricante=WDC&smart_197_raw=40&datacenter=phx1&delta7_197=12
# Acepta cualquiera de las 17 variables del modelo, más los alias "reasignados" y "pendientes".
# Las que no se envían se rellenan con su valor típico (lo hace predecir()).
# Un parámetro que no existe da error 400, en lugar de ignorarse sin avisar.
@app.route("/predict", methods=["GET"])
def predict_query():
    try:
        datos = {}
        for clave, valor in request.args.items():
            variable = ALIAS_QUERY.get(clave, clave)
            if variable in datos:
                raise ValueError("La variable " + variable + " se ha enviado dos veces (con su nombre y con su alias)")
            datos[variable] = valor

        return jsonify(predecir(datos))

    except ValueError as error:
        return jsonify({"error": str(error)}), 400


# Recibe los datos del disco mediante un JSON en el body de la petición (POST).
#   Un disco:   {"fabricante": "Seagate", "smart_5_raw": 192, "smart_197_raw": 10616}
#   Varios:     {"discos": [{...}, {...}]}   (como model/ejemplos/varios_discos.json)
@app.route("/predict", methods=["POST"])
def predict_json():
    # Comprobamos que la petición contiene JSON
    if not request.is_json:
        return jsonify({"error": "El contenido debe ser JSON (cabecera Content-Type: application/json)"}), 400

    # Intentamos obtener los datos del JSON
    datos = request.get_json(silent=True)

    # Comprobamos que el JSON se ha podido interpretar
    if datos is None:
        return jsonify({"error": "El cuerpo debe contener un JSON válido"}), 400

    try:
        # Varios discos a la vez
        if isinstance(datos, dict) and "discos" in datos:
            if len(datos) > 1:
                raise ValueError("Si envías varios discos, el JSON solo puede tener la clave \"discos\"")
            resultados = predecir_varios(datos["discos"])
            return jsonify({"n_discos": len(resultados), "resultados": resultados})

        # Un solo disco: enviamos los datos al modelo y devolvemos la predicción
        return jsonify(predecir(datos))

    except ValueError as error:
        return jsonify({"error": str(error)}), 400


# ---------------------------------------------------------------------------
# Manejo de errores: todas las respuestas de error son JSON (por defecto Flask devuelve una página HTML).
# ---------------------------------------------------------------------------
MENSAJES_ERROR = {
    404: "Ruta no encontrada. Abre GET / para ver las rutas disponibles. "
         "En /predict/<fabricante>/<reasignados>/<pendientes> los dos números deben ser enteros mayores o iguales que 0.",
    405: "Método HTTP no permitido en esta ruta. Abre GET / para ver qué método usa cada ruta.",
}


# 404, 405 y el resto de errores HTTP que lanza Flask
@app.errorhandler(HTTPException)
def error_http(error):
    respuesta = error.get_response()  # conserva las cabeceras (por ejemplo "Allow" en el 405)
    respuesta.data = app.json.dumps({"error": MENSAJES_ERROR.get(error.code, error.description), "codigo": error.code})
    respuesta.content_type = "application/json"
    return respuesta


# Cualquier fallo inesperado del servidor: se registra en el log (lo vemos en Render > Logs)
# y el cliente recibe un 500 en JSON, sin detalles internos.
@app.errorhandler(Exception)
def error_interno(error):
    app.logger.exception("Error no controlado: %s", error)
    return jsonify({"error": "Error interno del servidor", "codigo": 500}), 500


# Arranca el servidor solo si ejecutamos python app.py directamente
if __name__ == "__main__":  # NOTA -> en Render se arranca con gunicorn (render.yaml), así que este bloque se ignora.
    app.run(debug=True)  # Reinicia la app sola al guardar y muestra errores detallados.
