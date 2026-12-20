import psycopg

from fastapi import APIRouter, Response
from prometheus_client import (
    CollectorRegistry,
    Gauge,
    generate_latest,
    CONTENT_TYPE_LATEST,
)

from app.db import get_connection


router = APIRouter()


@router.get("/metrics", include_in_schema=False)
def metrics():
    registry = CollectorRegistry()

    db_up = Gauge(
        "serviceops_db_up",
        "Database availability",
        registry=registry,
    )

    services = Gauge(
        "serviceops_services",
        "Enabled services by status",
        ["status"],
        registry=registry,
    )

    incidents = Gauge(
        "serviceops_open_incidents",
        "Open incidents by source",
        ["source"],
        registry=registry,
    )

    try:
        with get_connection() as conn:
            service_rows = conn.execute("""
                SELECT current_status, COUNT(*) AS count
                FROM serviceops.services
                WHERE is_enabled = TRUE
                GROUP BY current_status
            """).fetchall()

            incident_rows = conn.execute("""
                SELECT source, COUNT(*) AS count
                FROM serviceops.incidents
                WHERE status = 'open'
                GROUP BY source
            """).fetchall()

            timestamp = conn.execute("""
                SELECT COALESCE(
                    EXTRACT(EPOCH FROM MAX(last_checked_at)),
                    0
                ) AS value
                FROM serviceops.services
                WHERE is_enabled = TRUE
            """).fetchone()

        db_up.set(1)

        for status in ("healthy", "unhealthy", "unknown"):
            services.labels(status=status).set(0)

        for source in ("manual", "monitor"):
            incidents.labels(source=source).set(0)

        for row in service_rows:
            services.labels(
                status=row["current_status"]
            ).set(row["count"])

        for row in incident_rows:
            incidents.labels(
                source=row["source"]
            ).set(row["count"])

        last_check = Gauge(
            "serviceops_last_check_timestamp_seconds",
            "Most recent monitoring check timestamp",
            registry=registry,
        )

        last_check.set(float(timestamp["value"]))

    except psycopg.Error:
        db_up.set(0)

    return Response(
        content=generate_latest() + generate_latest(registry),
        media_type=CONTENT_TYPE_LATEST,
    )
