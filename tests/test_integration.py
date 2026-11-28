import os
import uuid

import pytest
from fastapi.testclient import TestClient

from app.db import get_connection
from app.main import app


def test_service_incident_lifecycle():
    # Never run integration writes against production
    if os.getenv("PGDATABASE") != "serviceops_test_db":
        pytest.skip("Requires the dedicated test database")

    with get_connection() as conn:
        assert conn.info.dbname == "serviceops_test_db"
        assert conn.info.user == "serviceops_app"
        assert conn.info.host == "127.0.0.1"

    name = f"test-service-{uuid.uuid4().hex[:8]}"
    service_id = None
    incident_id = None

    try:
        with TestClient(app) as client:
            # Create service
            response = client.post(
                "/services",
                json={
                    "name": name,
                    "target_url": "https://example.com/health",
                },
            )
            assert response.status_code == 201, response.text
            service_id = response.json()["id"]

            # Read and update service
            assert client.get(
                f"/services/{service_id}"
            ).status_code == 200

            response = client.patch(
                f"/services/{service_id}",
                json={"is_enabled": False},
            )
            assert response.status_code == 200
            assert response.json()["is_enabled"] is False

            # Create incident
            response = client.post(
                "/incidents",
                json={
                    "service_id": service_id,
                    "title": "Integration test incident",
                },
            )
            assert response.status_code == 201, response.text
            incident_id = response.json()["id"]

            # Service deletion must be blocked
            assert client.delete(
                f"/services/{service_id}"
            ).status_code == 409

            # Resolve incident
            response = client.patch(
                f"/incidents/{incident_id}/resolve"
            )
            assert response.status_code == 200
            assert response.json()["status"] == "resolved"
            assert response.json()["resolved_at"] is not None

    finally:
        # Cleanup test records, including after assertion failures
        with get_connection() as conn:
            if incident_id is not None:
                conn.execute(
                    "DELETE FROM serviceops.incidents WHERE id = %s",
                    (incident_id,),
                )
            if service_id is not None:
                conn.execute(
                    "DELETE FROM serviceops.services WHERE id = %s",
                    (service_id,),
                )
