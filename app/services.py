import psycopg
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, HttpUrl

from app.db import get_connection


router = APIRouter(prefix="/services", tags=["Services"])


class ServiceCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    target_url: HttpUrl


@router.post("", status_code=201)
def create_service(service: ServiceCreate):
    try:
        with get_connection() as conn:
            result = conn.execute(
                """
                INSERT INTO serviceops.services (name, target_url)
                VALUES (%s, %s)
                RETURNING id, name, target_url,
                          current_status, is_enabled
                """,
                (service.name, str(service.target_url)),
            )
            return result.fetchone()

    except psycopg.errors.UniqueViolation:
        raise HTTPException(
            status_code=409,
            detail="Service already exists",
        )
    except psycopg.OperationalError:
        raise HTTPException(
            status_code=503,
            detail="Database unavailable",
        )


@router.get("")
def list_services():
    try:
        with get_connection() as conn:
            return conn.execute(
                """
                SELECT id, name, target_url,
                       current_status, is_enabled
                FROM serviceops.services
                ORDER BY id
                """
            ).fetchall()

    except psycopg.OperationalError:
        raise HTTPException(
            status_code=503,
            detail="Database unavailable",
        )

@router.get("/{service_id}")
def get_service(service_id: int):
    with get_connection() as conn:
        result = conn.execute(
            """
            SELECT id, name, target_url, current_status, is_enabled
            FROM serviceops.services
            WHERE id = %s
            """,
            (service_id,),
        ).fetchone()

    if result is None:
        raise HTTPException(status_code=404, detail="Service not found")

    return result


class ServiceUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    target_url: HttpUrl | None = None
    is_enabled: bool | None = None


@router.patch("/{service_id}")
def update_service(service_id: int, service: ServiceUpdate):
    changes = service.model_dump(exclude_unset=True)

    if not changes or any(value is None for value in changes.values()):
        raise HTTPException(status_code=422, detail="Invalid update")

    try:
        with get_connection() as conn:
            result = conn.execute(
                """
                UPDATE serviceops.services
                SET name = COALESCE(%s, name),
                    target_url = COALESCE(%s, target_url),
                    is_enabled = COALESCE(%s, is_enabled),
                    updated_at = NOW()
                WHERE id = %s
                RETURNING id, name, target_url,
                          current_status, is_enabled
                """,
                (
                    service.name,
                    str(service.target_url) if service.target_url else None,
                    service.is_enabled,
                    service_id,
                ),
            ).fetchone()

    except psycopg.errors.UniqueViolation:
        raise HTTPException(status_code=409, detail="Service name already exists")

    if result is None:
        raise HTTPException(status_code=404, detail="Service not found")

    return result


@router.delete("/{service_id}", status_code=204)
def delete_service(service_id: int):
    try:
        with get_connection() as conn:
            result = conn.execute(
                """
                DELETE FROM serviceops.services
                WHERE id = %s
                RETURNING id
                """,
                (service_id,),
            ).fetchone()

    except psycopg.errors.ForeignKeyViolation:
        raise HTTPException(
            status_code=409,
            detail="Service has associated incidents",
        )

    except psycopg.OperationalError:
        raise HTTPException(
            status_code=503,
            detail="Database unavailable",
        )

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="Service not found",
        )
