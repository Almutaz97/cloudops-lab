import psycopg
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.db import get_connection

router = APIRouter(prefix="/incidents", tags=["Incidents"])


class IncidentCreate(BaseModel):
    service_id: int = Field(gt=0)
    title: str = Field(min_length=1, max_length=200)
    description: str | None = None


@router.post("", status_code=201)
def create_incident(incident: IncidentCreate):
    try:
        with get_connection() as conn:
            return conn.execute(
                """
                INSERT INTO serviceops.incidents
                    (service_id, title, description)
                VALUES (%s, %s, %s)
                RETURNING id, service_id, title,
                          description, status, opened_at
                """,
                (
                    incident.service_id,
                    incident.title,
                    incident.description,
                ),
            ).fetchone()

    except psycopg.errors.ForeignKeyViolation:
        raise HTTPException(
            status_code=404,
            detail="Service not found",
        )
    except psycopg.OperationalError:
        raise HTTPException(
            status_code=503,
            detail="Database unavailable",
        )


@router.get("")
def list_incidents():
    try:
        with get_connection() as conn:
            return conn.execute(
                """
                SELECT i.id, i.service_id,
                       s.name AS service_name,
                       i.title, i.description,
                       i.status, i.opened_at, i.resolved_at
                FROM serviceops.incidents i
                JOIN serviceops.services s
                    ON s.id = i.service_id
                ORDER BY i.opened_at DESC, i.id DESC
                """
            ).fetchall()

    except psycopg.OperationalError:
        raise HTTPException(
            status_code=503,
            detail="Database unavailable",
        )

@router.patch("/{incident_id}/resolve")
def resolve_incident(incident_id: int):
    try:
        with get_connection() as conn:
            result = conn.execute(
                """
                UPDATE serviceops.incidents
                SET status = 'resolved',
                    resolved_at = COALESCE(resolved_at, NOW())
                WHERE id = %s
                RETURNING id, service_id, title,
                          status, opened_at, resolved_at
                """,
                (incident_id,),
            ).fetchone()

    except psycopg.OperationalError:
        raise HTTPException(
            status_code=503,
            detail="Database unavailable",
        )

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="Incident not found",
        )

    return result
