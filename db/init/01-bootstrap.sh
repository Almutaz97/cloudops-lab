#!/usr/bin/env bash

set -euo pipefail

psql -X \
    -U "$POSTGRES_USER" \
    -d "$POSTGRES_DB" \
    -v ON_ERROR_STOP=1 \
    -v app_password="$SERVICEOPS_DB_APP_PASSWORD" \
    --single-transaction <<'SQL'

CREATE ROLE serviceops_owner NOLOGIN;

CREATE ROLE serviceops_app
    LOGIN PASSWORD :'app_password';

CREATE SCHEMA serviceops
    AUTHORIZATION serviceops_owner;

GRANT CONNECT ON DATABASE serviceops_db
    TO serviceops_app;

GRANT USAGE ON SCHEMA serviceops
    TO serviceops_app;

ALTER DEFAULT PRIVILEGES
    FOR ROLE serviceops_owner
    IN SCHEMA serviceops
    GRANT SELECT, INSERT, UPDATE, DELETE
    ON TABLES TO serviceops_app;

ALTER DEFAULT PRIVILEGES
    FOR ROLE serviceops_owner
    IN SCHEMA serviceops
    GRANT USAGE, SELECT
    ON SEQUENCES TO serviceops_app;

SQL

bash /serviceops/scripts/migrate-db.sh \
    "$POSTGRES_DB" container
