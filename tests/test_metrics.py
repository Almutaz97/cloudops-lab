from unittest.mock import MagicMock, Mock

import psycopg
from fastapi.testclient import TestClient

from app import metrics
from app.main import app


def test_metrics_database_available(monkeypatch):
    connection = MagicMock()
    conn = connection.__enter__.return_value

    conn.execute.side_effect = [
        Mock(fetchall=Mock(return_value=[
            {"current_status": "healthy", "count": 2}
        ])),
        Mock(fetchall=Mock(return_value=[
            {"source": "monitor", "count": 1}
        ])),
        Mock(fetchone=Mock(return_value={
            "value": 1234
        })),
    ]

    monkeypatch.setattr(
        metrics,
        "get_connection",
        lambda: connection,
    )

    response = TestClient(app).get("/metrics")

    assert response.status_code == 200
    assert "serviceops_db_up 1.0" in response.text
    assert 'serviceops_services{status="healthy"} 2.0' in response.text
    assert 'serviceops_open_incidents{source="monitor"} 1.0' in response.text


def test_metrics_database_unavailable(monkeypatch):
    def unavailable():
        raise psycopg.OperationalError("Database unavailable")

    monkeypatch.setattr(
        metrics,
        "get_connection",
        unavailable,
    )

    response = TestClient(app).get("/metrics")

    assert response.status_code == 200
    assert "serviceops_db_up 0.0" in response.text
