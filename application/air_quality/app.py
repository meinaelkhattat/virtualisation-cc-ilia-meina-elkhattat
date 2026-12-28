import json
import logging
import os
import time
import uuid

import pika

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
logging.getLogger("pika").setLevel(logging.WARNING)

RABBITMQ_URL = os.getenv("RABBITMQ_URL", "amqp://guest:guest@localhost:5672/")
EXCHANGE = "emiot.events"
QUEUE = "air_quality"

# Seuils de détection, réglables par variables d'environnement
MIN_VALUE = float(os.getenv("MIN_VALUE", "0"))
MAX_VALUE = float(os.getenv("MAX_VALUE", "100"))


# Ajouter un identifiant et l'indicateur d'anomalie à la mesure
def analyze(event):
    event["event_id"] = str(uuid.uuid4())
    event["anomaly"] = not MIN_VALUE <= event["value"] <= MAX_VALUE
    return event


# Traiter une mesure reçue de RabbitMQ
def on_message(channel, method, properties, body):
    try:
        event = analyze(json.loads(body))
    except (ValueError, KeyError, TypeError):
        logging.warning("Mesure rejetee : %s", body)
        channel.basic_reject(method.delivery_tag, requeue=False)
        return

    status = "ANOMALIE" if event["anomaly"] else "normale"
    logging.info("%s = %s : %s", QUEUE, event["value"], status)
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
