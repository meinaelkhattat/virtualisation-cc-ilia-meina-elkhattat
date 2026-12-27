import json
import logging
import os
import time

import pika

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
logging.getLogger("pika").setLevel(logging.WARNING)

RABBITMQ_URL = os.getenv("RABBITMQ_URL", "amqp://guest:guest@localhost:5672/")
EXCHANGE = "emiot.events"
RAW_QUEUE = "sensor.raw"
TYPES = ["temperature", "humidity", "air_quality"]


# Créer l'exchange, les queues et leurs liaisons si absents
def declare_queues(channel):
    channel.exchange_declare(EXCHANGE, exchange_type="topic", durable=True)
    channel.queue_declare(RAW_QUEUE, durable=True)
    channel.queue_bind(RAW_QUEUE, EXCHANGE, routing_key="sensor.raw")

    for name in TYPES:
        channel.queue_declare(name, durable=True)
        channel.queue_bind(name, EXCHANGE, routing_key=f"{name}.*")


# Lire le type d'un événement, ou None si l'événement est invalide
def read_type(body):
    try:
        event_type = json.loads(body)["type"]
    except (ValueError, KeyError, TypeError):
        return None
    return event_type if event_type in TYPES else None


# Traiter un événement brut : identifier son type puis le republier
def on_message(channel, method, properties, body):
    event_type = read_type(body)

    if event_type is None:
        logging.warning("Evenement rejete : %s", body)
        channel.basic_reject(method.delivery_tag, requeue=False)
        return

    routing_key = f"{event_type}.measurement"
    channel.basic_publish(
        EXCHANGE, routing_key, body, properties=properties, mandatory=True
    )

    # Le message brut est retiré seulement après sa republication
    channel.basic_ack(method.delivery_tag)
    logging.info("Evenement route vers %s", routing_key)


def main():
    while True:
        try:
            connection = pika.BlockingConnection(pika.URLParameters(RABBITMQ_URL))
            channel = connection.channel()
            channel.confirm_delivery()
            declare_queues(channel)
            channel.basic_qos(prefetch_count=1)
            channel.basic_consume(RAW_QUEUE, on_message)
            logging.info("Triage en attente d'evenements")
            channel.start_consuming()
        except (pika.exceptions.AMQPError, OSError) as error:
            logging.warning("RabbitMQ indisponible (%r), nouvel essai dans 5 s", error)
            time.sleep(5)


if __name__ == "__main__":
    main()
