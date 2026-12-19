import logging
import signal
from threading import Event

import psycopg

from app.config import get_settings, get_worker_settings, WorkerSettings
from app.db import get_connection
from app.health_check import check_target
from app.monitor_store import record_check


logger = logging.getLogger("serviceops.worker")


def load_services():
    with get_connection() as conn:
        return conn.execute(
            """
            SELECT id, target_url
            FROM serviceops.services
            WHERE is_enabled = TRUE
            ORDER BY id
            """
        ).fetchall()


def run_cycle(settings: WorkerSettings):
    services = load_services()

    for service in services:
        service_id = service["id"]
        target_url = service["target_url"]

        try:
            result = check_target(
                target_url,
                settings.allowed_origins,
                settings.timeout,
            )

        except ValueError:
            logger.warning(
                "Monitoring target rejected: service_id=%s",
                service_id,
            )
            continue

        record_check(service_id, target_url, result)

        logger.info(
            "service_id=%s healthy=%s http_status=%s response_ms=%s",
            service_id,
            result.healthy,
            result.http_status,
            result.response_ms,
        )


def main():
    app_settings = get_settings()
    settings = get_worker_settings()

    logging.basicConfig(
        level=app_settings.log_level,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )

    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    stop_event = Event()

    def shutdown(signum, frame):
        stop_event.set()

    signal.signal(signal.SIGTERM, shutdown)
    signal.signal(signal.SIGINT, shutdown)

    logger.info("Monitoring worker started")

    try:
        while not stop_event.is_set():
            try:
                run_cycle(settings)

            except psycopg.OperationalError:
                logger.error("Database unavailable; retrying")

            stop_event.wait(settings.interval)

    finally:
        logger.info("Monitoring worker stopped")


if __name__ == "__main__":
    main()
