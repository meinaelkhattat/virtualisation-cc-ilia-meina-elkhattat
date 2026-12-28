import json
import logging
import os
import time
import uuid

import pika
from pymongo import MongoClient
from pymongo.errors import PyMongoError

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
logging.getLogger("pika").setLevel(logging.WARNING)

RABBITMQ_URL = os.getenv("RABBITMQ_URL", "amqp://guest:guest@localhost:5672/")
MONGO_URL = os.getenv("MONGO_URL", "mongodb://localhost:27017/")
EXCHANGE = "emiot.events"
QUEUE = "air_quality"

# Seuils de détection, réglables par variables d'environnement
MIN_VALUE = float(os.getenv("MIN_VALUE", "0"))
MAX_VALUE = float(os.getenv("MAX_VALUE", "100"))

# Base "emiot", collection "measurements"
measurements = MongoClient(MONGO_URL, serverSelectionTimeoutMS=5000).emiot.measurements


# Ajouter un identifiant et l'indicateur d'anomalie à la mesure
def analyze(event):
    event["event_id"] = str(uuid.uuid4())
    event["anomaly"] = not MIN_VALUE <= event["value"] <= MAX_VALUE
    return event


# Analyser une mesure reçue de RabbitMQ puis l'enregistrer
def on_message(channel, method, properties, body):
    try:
        event = analyze(json.loads(body))
        measurements.insert_one(event)
    except (ValueError, KeyError, TypeError, OverflowError):
        logging.warning("Mesure rejetee : %s", body)
        channel.basic_reject(method.delivery_tag, requeue=False)
        return
    except PyMongoError as error:
        # La mesure retourne dans la queue pour être traitée plus tard
        logging.warning("MongoDB indisponible (%s), mesure remise en attente", error)
        time.sleep(5)
        channel.basic_nack(method.delivery_tag, requeue=True)
        return

    status = "ANOMALIE" if event["anomaly"] else "normale"
    logging.info("%s = %s : %s, enregistree", QUEUE, event["value"], status)
    channel.basic_ack(method.delivery_tag)


def main():
    while True:
        try:
            connection = pika.BlockingConnection(pika.URLParameters(RABBITMQ_URL))
            channel = connection.channel()
            channel.exchange_declare(EXCHANGE, exchange_type="topic", durable=True)
            channel.queue_declare(QUEUE, durable=True)
            channel.queue_bind(QUEUE, EXCHANGE, routing_key=f"{QUEUE}.*")
            channel.basic_qos(prefetch_count=1)
            channel.basic_consume(QUEUE, on_message)
            logging.info("Service %s pret (seuils %s a %s)", QUEUE, MIN_VALUE, MAX_VALUE)
            channel.start_consuming()
        except (pika.exceptions.AMQPError, OSError) as error:
            logging.warning("RabbitMQ indisponible (%r), nouvel essai dans 5 s", error)
            time.sleep(5)


if __name__ == "__main__":
    main()
