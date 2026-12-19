from app.db import get_connection
from app.health_check import HealthCheckResult


FAILURE_THRESHOLD = 3


def record_check(
    service_id: int,
    target_url: str,
    result: HealthCheckResult,
) -> None:

    status = "healthy" if result.healthy else "unhealthy"

    with get_connection() as conn:

        service = conn.execute(
            """
            UPDATE serviceops.services
            SET current_status = %s,
                last_checked_at = NOW(),
                last_response_ms = %s,
                last_http_status = %s,
                consecutive_failures = CASE
                    WHEN %s THEN 0
                    ELSE consecutive_failures + 1
                END,
                updated_at = NOW()
            WHERE id = %s
              AND is_enabled = TRUE
              AND target_url = %s
            RETURNING consecutive_failures
            """,
            (
                status,
                result.response_ms,
                result.http_status,
                result.healthy,
                service_id,
                target_url,
            ),
        ).fetchone()

        if service is None:
            return

        if result.healthy:
            conn.execute(
                """
                UPDATE serviceops.incidents
                SET status = 'resolved',
                    resolved_at = NOW()
                WHERE service_id = %s
                  AND status = 'open'
                  AND source = 'monitor'
                """,
                (service_id,),
            )

        elif service["consecutive_failures"] >= FAILURE_THRESHOLD:
            conn.execute(
                """
                INSERT INTO serviceops.incidents
                    (service_id, title, description, source)
                VALUES (%s, %s, %s, 'monitor')
                ON CONFLICT (service_id)
                WHERE status = 'open'
                  AND source = 'monitor'
                DO NOTHING
                """,
                (
                    service_id,
                    "Automatic health check failure",
                    result.error,
                ),
            )
