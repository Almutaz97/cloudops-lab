import os

from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    app_name: str
    log_level: str


def get_settings() -> Settings:
    app_name = os.getenv("SERVICEOPS_APP_NAME", "ServiceOps")
    log_level = os.getenv("SERVICEOPS_LOG_LEVEL", "INFO").upper()

    allowed_levels = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}

    if log_level not in allowed_levels:
        raise ValueError(f"Invalid log level: {log_level}")

    return Settings(
        app_name=app_name,
        log_level=log_level,
    )

@dataclass(frozen=True)
class WorkerSettings:
    interval: int
    timeout: int
    allowed_origins: frozenset[str]


def get_worker_settings() -> WorkerSettings:
    from app.monitor_policy import validate_target_url

    interval = int(
        os.getenv("SERVICEOPS_MONITOR_INTERVAL", "15")
    )

    timeout = int(
        os.getenv("SERVICEOPS_MONITOR_TIMEOUT", "3")
    )

    allowed_origins = frozenset(
        origin.strip()
        for origin in os.getenv(
            "SERVICEOPS_MONITOR_ALLOWED_ORIGINS", ""
        ).split(",")
        if origin.strip()
    )

    if interval <= 0 or timeout <= 0:
        raise ValueError("Invalid monitoring timing")

    if not allowed_origins:
        raise ValueError("No monitoring destinations configured")

    for origin in allowed_origins:
        validate_target_url(origin, {origin})

    return WorkerSettings(
        interval=interval,
        timeout=timeout,
        allowed_origins=allowed_origins,
    )
