from unittest.mock import patch
import psycopg

from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_readiness():
    with patch("app.main.get_connection") as mock_connection:
        response = client.get("/ready")

    assert response.status_code == 200
    assert response.json() == {"status": "ready"}
    mock_connection.assert_called_once()

def test_unknown_endpoint():
    response = client.get("/nonexistent")
    assert response.status_code == 404


def test_method_not_allowed():
    response = client.post("/health")
    assert response.status_code == 405

def test_readiness_database_unavailable():
    with patch(
        "app.main.get_connection",
        side_effect=psycopg.OperationalError("Simulated DB failure"),
    ):
        response = client.get("/ready")

    assert response.status_code == 503
    assert response.json() == {"detail": "Database unavailable"}
