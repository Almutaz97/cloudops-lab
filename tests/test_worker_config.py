import pytest

from app.config import get_worker_settings


def test_worker_settings(monkeypatch):
    monkeypatch.setenv(
        "SERVICEOPS_MONITOR_ALLOWED_ORIGINS",
        "http://127.0.0.1:9000",
    )
    monkeypatch.setenv("SERVICEOPS_MONITOR_INTERVAL", "15")
    monkeypatch.setenv("SERVICEOPS_MONITOR_TIMEOUT", "3")

    settings = get_worker_settings()

    assert settings.interval == 15
    assert settings.timeout == 3
    assert settings.allowed_origins == {
        "http://127.0.0.1:9000"
    }


def test_missing_allowlist(monkeypatch):
    monkeypatch.delenv(
        "SERVICEOPS_MONITOR_ALLOWED_ORIGINS",
        raising=False,
    )

    with pytest.raises(ValueError):
        get_worker_settings()


def test_invalid_interval(monkeypatch):
    monkeypatch.setenv("SERVICEOPS_MONITOR_INTERVAL", "0")

    with pytest.raises(ValueError, match="timing"):
        get_worker_settings()


def test_forbidden_origin(monkeypatch):
    monkeypatch.setenv(
        "SERVICEOPS_MONITOR_ALLOWED_ORIGINS",
        "http://169.254.169.254:80",
    )

    with pytest.raises(ValueError):
        get_worker_settings()
