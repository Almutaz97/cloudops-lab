# ServiceOps — Local Infrastructure Deployment

## Architecture

ServiceOps is a containerized infrastructure and incident
management platform.

Components:

- FastAPI application
- Independent monitoring worker
- PostgreSQL 14
- Nginx reverse proxy with TLS
- Prometheus metrics and alerting
- Grafana provisioned dashboard
- Persistent Docker volumes

## Prerequisites

- Docker Engine
- Docker Compose
- OpenSSL

## Initial Setup

Create local credentials on a fresh installation:

```bash
(
    set -e
    set -o noclobber
    umask 077
    printf 'DB_ADMIN_PASSWORD=%s\nDB_APP_PASSWORD=%s\nGRAFANA_ADMIN_PASSWORD=%s\n' \
        "$(openssl rand -hex 24)" \
        "$(openssl rand -hex 24)" \
        "$(openssl rand -hex 24)" > .env.compose
)
```

Generate a local TLS certificate:

```bash
mkdir -p -m 700 deploy/nginx/tls

(
    umask 077

    openssl req -x509 -newkey rsa:2048 \
        -sha256 -nodes -days 90 \
        -keyout deploy/nginx/tls/server.key \
        -out deploy/nginx/tls/server.crt \
        -subj "/CN=localhost" \
        -addext "subjectAltName=DNS:localhost,IP:127.0.0.1"
)
```

Do not overwrite existing credentials or certificates
when restarting an existing deployment.

## Start the Platform

```bash
docker compose --env-file .env.compose build api

docker compose --env-file .env.compose up -d \
    --wait --wait-timeout 180
```

## Local Endpoints

- API documentation: https://127.0.0.1:8443/docs
- Readiness: https://127.0.0.1:8443/ready
- Prometheus: http://127.0.0.1:9090
- Grafana: http://127.0.0.1:3000

## Operations

View container status:

```bash
docker compose --env-file .env.compose ps
```

Create a database backup:

```bash
./scripts/backup-db.sh container
```

Apply pending database migrations:

```bash
docker compose --env-file .env.compose exec -T db \
    bash /serviceops/scripts/migrate-db.sh serviceops_db container
```

Stop the platform while preserving data:

```bash
docker compose --env-file .env.compose down
```

## Validation

- 36 automated tests passed.
- HTTP failure and recovery verified.
- Automatic incident creation and resolution verified.
- Prometheus API failure alert verified.
- Database backup and restore verified.
- Container recreation and data persistence verified.
- Grafana dashboard provisioning verified.

## Security

- Application containers run as non-root.
- Read-only application container filesystems.
- Linux capabilities dropped from API and worker.
- PostgreSQL is not published to the host.
- Monitoring uses an explicit destination allowlist.
- Credentials and TLS private keys are excluded from Git.
- Published ports are bound to localhost.

## Current Limitations

This is a local infrastructure lab, not a public
production deployment.

- Self-signed TLS certificate.
- Local environment-based secrets.
- API authentication is not yet implemented.
- Single monitoring worker.
- Fixed IPv4 monitoring allowlist.
- Prometheus alerts without external notifications.
- Local database backup storage.

Cloud deployment and infrastructure automation
will be implemented in the next phase.
