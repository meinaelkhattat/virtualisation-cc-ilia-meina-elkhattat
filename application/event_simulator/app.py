import logging
import os
import random
import sys
from datetime import datetime, timezone

import requests

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")

API_URL = os.getenv("API_URL", "http://localhost:5000")

# Capteurs simulés : les plages dépassent les seuils pour créer des anomalies
SENSORS = [
    {"sensor_id": "sensor-001", "type": "temperature", "unit": "celsius", "min": 0, "max": 45},
    {"sensor_id": "sensor-002", "type": "humidity", "unit": "percent", "min": 15, "max": 85},
    {"sensor_id": "sensor-003", "type": "air_quality", "unit": "aqi", "min": 0, "max": 150},
]


# Inventer une mesure pour un capteur choisi au hasard
def generate_event():
    sensor = random.choice(SENSORS)
    return {
        "sensor_id": sensor["sensor_id"],
        "type": sensor["type"],
        "value": round(random.uniform(sensor["min"], sensor["max"]), 1),
        "unit": sensor["unit"],
        "timestamp": datetime.now(timezone.utc).isoformat()
    }


# Envoyer une seule mesure puis s'arrêter
def main():
    event = generate_event()
    try:
        response = requests.post(f"{API_URL}/api/events", json=event, timeout=10)
        response.raise_for_status()
    except requests.RequestException as error:
        logging.error("Envoi impossible : %s", error)
        sys.exit(1)  # signale l'échec à Docker et à Kubernetes

    logging.info("Mesure envoyee : %s = %s %s", event["type"], event["value"], event["unit"])


if __name__ == "__main__":
    main()
