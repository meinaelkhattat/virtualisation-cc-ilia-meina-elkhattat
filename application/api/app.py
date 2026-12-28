import json
import os
from datetime import datetime, timezone

import pika
from flask import Flask, request, jsonify, send_from_directory
from flask_swagger_ui import get_swaggerui_blueprint
from pymongo import MongoClient
from pymongo.errors import PyMongoError

app = Flask(__name__)


# Configuration de Swagger UI
SWAGGER_URL = "/api/docs"
API_URL = "/api/openapi.yaml"

swaggerui_blueprint = get_swaggerui_blueprint(
    SWAGGER_URL,
    API_URL,
    config={"app_name": "EMIoT API"}
)

app.register_blueprint(swaggerui_blueprint)


# Rendre la specification OpenAPI accessible
@app.get("/api/openapi.yaml")
def openapi_spec():
    return send_from_directory(app.root_path, "openapi.yaml")


# Types de mesure acceptés
TYPES = ["temperature", "humidity", "air_quality"]


# Configuration de RabbitMQ (adresse fournie par variable d'environnement)
RABBITMQ_URL = os.getenv("RABBITMQ_URL", "amqp://guest:guest@localhost:5672/")
EXCHANGE = "emiot.events"
RAW_QUEUE = "sensor.raw"
RAW_ROUTING_KEY = "sensor.raw"


# Configuration de MongoDB : base "emiot", collection "measurements"
MONGO_URL = os.getenv("MONGO_URL", "mongodb://localhost:27017/")
measurements = MongoClient(MONGO_URL, serverSelectionTimeoutMS=5000).emiot.measurements

# Nombre maximal de mesures renvoyées par requête
MAX_RESULTS = 100


# Publier un événement brut dans RabbitMQ
def publish_event(event):
    parameters = pika.URLParameters(RABBITMQ_URL)
    parameters.socket_timeout = 5

    # Une connexion par publication : pika n'est pas prévu pour partager
    # une même connexion entre les threads de Flask.
    connection = pika.BlockingConnection(parameters)
    try:
        channel = connection.channel()

        # Création de l'exchange, de la queue et de leur liaison si absents
        channel.exchange_declare(
            exchange=EXCHANGE, exchange_type="topic", durable=True
        )
        channel.queue_declare(queue=RAW_QUEUE, durable=True)
        channel.queue_bind(
            queue=RAW_QUEUE, exchange=EXCHANGE, routing_key=RAW_ROUTING_KEY
        )

        # RabbitMQ doit confirmer la réception du message
        channel.confirm_delivery()
        channel.basic_publish(
            exchange=EXCHANGE,
            routing_key=RAW_ROUTING_KEY,
            body=json.dumps(event),
            properties=pika.BasicProperties(
                content_type="application/json",
                delivery_mode=2  # message conservé sur disque
            ),
            mandatory=True
        )
    finally:
        if connection.is_open:
            connection.close()


# Vérifier que l'API fonctionne
@app.get("/api/health")
def health():
    return jsonify({"status": "ok"}), 200


# Recevoir une mesure IoT
@app.post("/api/events")
def create_event():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Un objet JSON est attendu"}), 400

    required = ["sensor_id", "type", "value"]

    if any(field not in data for field in required):
        return jsonify({"error": "Champs obligatoires manquants"}), 400

    if data["type"] not in TYPES:
        return jsonify({"error": "Type de mesure invalide"}), 400

    if isinstance(data["value"], bool) or not isinstance(data["value"], (int, float)):
        return jsonify({"error": "La valeur doit être numérique"}), 400

    event = {
        "sensor_id": data["sensor_id"],
        "type": data["type"],
        "value": data["value"],
        "unit": data.get("unit", ""),
        "timestamp": data.get(
            "timestamp",
            datetime.now(timezone.utc).isoformat()
        )
    }

    try:
        publish_event(event)
    except (pika.exceptions.AMQPError, OSError):
        app.logger.exception("Publication dans RabbitMQ impossible")
        return jsonify({"error": "Service de messagerie indisponible"}), 503

    return jsonify(event), 202


# Consulter les mesures enregistrées, avec filtres facultatifs
@app.get("/api/measurements")
def get_measurements():
    filters = {}
    event_type = request.args.get("type")
    anomaly = request.args.get("anomaly")

    if event_type is not None:
        if event_type not in TYPES:
            return jsonify({"error": "Type de mesure invalide"}), 400
        filters["type"] = event_type

    if anomaly is not None:
        if anomaly not in ["true", "false"]:
            return jsonify({"error": "anomaly doit valoir true ou false"}), 400
        filters["anomaly"] = anomaly == "true"

    try:
        # Mesures les plus récentes en premier, sans l'identifiant interne _id
        results = list(
            measurements.find(filters, {"_id": 0})
            .sort("timestamp", -1)
            .limit(MAX_RESULTS)
        )
    except PyMongoError:
        app.logger.exception("Lecture dans MongoDB impossible")
        return jsonify({"error": "Base de données indisponible"}), 503

    return jsonify(results), 200


# Démarrage de l'application Flask
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
