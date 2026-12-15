
from flask import Flask, request, jsonify
from datetime import datetime, timezone

app = Flask(__name__)

# Stockage temporaire des mesures en mémoire
# Nous ajouterons MongoDB et RabbitMQ ensuite.
measurements = []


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

    if data["type"] not in ["temperature", "humidity", "air_quality"]:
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

    measurements.append(event)
    return jsonify(event), 202


# Consulter les mesures reçues
@app.get("/api/measurements")
def get_measurements():
    return jsonify(measurements), 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
