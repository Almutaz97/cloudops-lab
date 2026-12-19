from unittest.mock import Mock, call

from app import worker
from app.config import WorkerSettings
from app.health_check import HealthCheckResult


def test_worker_cycle(monkeypatch):
    settings = WorkerSettings(
        interval=15,
        timeout=3,
        allowed_origins=frozenset({
            "http://127.0.0.1:9000"
        }),
    )

    blocked_url = "http://169.254.169.254/"
    allowed_url = "http://127.0.0.1:9000/"

    services = [
        {"id": 1, "target_url": blocked_url},
        {"id": 2, "target_url": allowed_url},
    ]

    result = HealthCheckResult(True, 200, 10)

    check = Mock(side_effect=[
        ValueError("Forbidden destination"),
        result,
    ])

    store = Mock()

    monkeypatch.setattr(
        worker, "load_services", lambda: services
    )
    monkeypatch.setattr(worker, "check_target", check)
    monkeypatch.setattr(worker, "record_check", store)

    worker.run_cycle(settings)

    assert check.call_args_list == [
        call(blocked_url, settings.allowed_origins, 3),
        call(allowed_url, settings.allowed_origins, 3),
    ]

    store.assert_called_once_with(
        2, allowed_url, result
    )
