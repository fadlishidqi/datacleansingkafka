import json
import signal
import sys
import logging
from typing import List

from confluent_kafka import Consumer, KafkaException

from apps.config import settings
from apps.services.data_processor import process_event
from apps.services.csv_exporter import export_batch


logger = logging.getLogger(__name__)

running = True


def _shutdown_handler(signum, frame):
    global running
    logger.info("Shutdown signal received...")
    running = False


def _create_consumer() -> Consumer:
    config = {
        "bootstrap.servers": settings.kafka_bootstrap_servers,
        "group.id": settings.kafka_group_id,
        "auto.offset.reset": settings.kafka_auto_offset_reset,
        "enable.auto.commit": False,  # manual commit (important)
    }

    # Optional SASL/SSL support
    if settings.kafka_security_protocol:
        config["security.protocol"] = settings.kafka_security_protocol

    if settings.kafka_sasl_mechanism:
        config["sasl.mechanism"] = settings.kafka_sasl_mechanism
        config["sasl.username"] = settings.kafka_username
        config["sasl.password"] = settings.kafka_password

    return Consumer(config)


def start_consumer():
    global running

    consumer = _create_consumer()
    consumer.subscribe([settings.kafka_topic])

    logger.info(f"Connected to Kafka topic: {settings.kafka_topic}")

    batch: List[dict] = []

    # Graceful shutdown signals
    signal.signal(signal.SIGTERM, _shutdown_handler)
    signal.signal(signal.SIGINT, _shutdown_handler)

    try:
        while running:
            msg = consumer.poll(timeout=1.0)

            if msg is None:
                continue

            if msg.error():
                logger.error(f"Kafka error: {msg.error()}")
                continue

            try:
                payload = json.loads(msg.value().decode("utf-8"))
                processed = process_event(payload)
                batch.append(processed)

                if len(batch) >= settings.batch_size:
                    _flush_batch(batch, consumer)
                    batch.clear()

            except Exception as e:
                logger.exception("Error processing message")
                # DO NOT commit offset here (so message can be retried)

        # Final flush on shutdown
        if batch:
            _flush_batch(batch, consumer)

    except KafkaException as e:
        logger.exception("Kafka exception occurred")
    finally:
        logger.info("Closing Kafka consumer...")
        consumer.close()


def _flush_batch(batch: List[dict], consumer: Consumer):
    try:
        export_batch(batch)
        consumer.commit(asynchronous=False)  # commit only after successful write
        logger.info(f"Committed {len(batch)} messages")

    except Exception:
        logger.exception("Batch write failed — offsets NOT committed")
        # No commit → messages will be reprocessed