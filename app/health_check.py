from dataclasses import dataclass
from time import perf_counter

import httpx

from app.monitor_policy import validate_target_url


@dataclass(frozen=True)
class HealthCheckResult:
    healthy: bool
    http_status: int | None
    response_ms: int | None
    error: str | None = None


def check_target(
    url: str,
    allowed_origins: frozenset[str],
    timeout: int,
) -> HealthCheckResult:

    validate_target_url(url, allowed_origins)

    start = perf_counter()

    try:
        with httpx.Client(
            timeout=timeout,
            follow_redirects=False,
            trust_env=False,
        ) as client:

            with client.stream("GET", url) as response:
                elapsed = int(
                    (perf_counter() - start) * 1000
                )

                status = response.status_code
                healthy = 200 <= status < 300

                return HealthCheckResult(
                    healthy=healthy,
                    http_status=status if 100 <= status <= 599 else None,
                    response_ms=elapsed,
                    error=None if healthy else f"HTTP {status}",
                )

    except httpx.RequestError as exc:
        return HealthCheckResult(
            healthy=False,
            http_status=None,
            response_ms=None,
            error=type(exc).__name__,
        )
