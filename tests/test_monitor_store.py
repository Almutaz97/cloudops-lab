import os
import uuid

import pytest

from app.db import get_connection
from app.health_check import HealthCheckResult
from app.monitor_store import record_check


def test_automatic_incident_lifecycle():
    if os.getenv("PGDATABASE") != "serviceops_test_db":
        pytest.skip("Requires the dedicated test database")

    url = "http://127.0.0.1:9000/health"
    name = f"monitor-test-{uuid.uuid4().hex[:8]}"

    healthy = HealthCheckResult(True, 200, 10)
    failed = HealthCheckResult(False, 503, 20, "HTTP 503")

    with get_connection() as conn:
        assert conn.info.dbname == "serviceops_test_db"
        assert conn.info.user == "serviceops_app"
        assert conn.info.host == "127.0.0.1"

        service_id = conn.execute(
            """
            INSERT INTO serviceops.services (name, target_url)
            VALUES (%s, %s)
            RETURNING id
            """,
            (name, url),
        ).fetchone()["id"]

    def incidents():
        with get_connection() as conn:
            return conn.execute(
                """
                SELECT id, source, status, resolved_at
                FROM serviceops.incidents
                WHERE service_id = %s
                ORDER BY id
                """,
                (service_id,),
            ).fetchall()

    try:
        # Healthy service
        record_check(service_id, url, healthy)
        assert incidents() == []

        # First and second failures
        record_check(service_id, url, failed)
        record_check(service_id, url, failed)
        assert incidents() == []

        # Third failure opens an incident
        record_check(service_id, url, failed)
        rows = incidents()

        assert len(rows) == 1
        assert rows[0]["status"] == "open"
        assert rows[0]["source"] == "monitor"

        # Repeated failure must not duplicate incidents
        record_check(service_id, url, failed)
        assert len(incidents()) == 1

        # Create a manual incident
        with get_connection() as conn:
            conn.execute(
                """
                INSERT INTO serviceops.incidents
                    (service_id, title)
                VALUES (%s, %s)
                """,
                (service_id, "Manual incident"),
            )

        # Recovery
        record_check(service_id, url, healthy)

        rows = incidents()

        assert len(rows) == 2
        assert rows[0]["status"] == "resolved"
        assert rows[0]["resolved_at"] is not None
        assert rows[1]["status"] == "open"
        assert rows[1]["source"] == "manual"

        with get_connection() as conn:
            service = conn.execute(
                """
                SELECT current_status, consecutive_failures,
                       last_http_status, last_checked_at
                FROM serviceops.services
                WHERE id = %s
                """,
                (service_id,),
            ).fetchone()

        assert service["current_status"] == "healthy"
        assert service["consecutive_failures"] == 0
        assert service["last_http_status"] == 200
        assert service["last_checked_at"] is not None

    finally:
        with get_connection() as conn:
            conn.execute(
                "DELETE FROM serviceops.incidents WHERE service_id = %s",
                (service_id,),
            )
            conn.execute(
                "DELETE FROM serviceops.services WHERE id = %s",
                (service_id,),
            )
