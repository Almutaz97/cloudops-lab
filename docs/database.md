# ServiceOps Database

## Technology
- PostgreSQL 14
- Python psycopg
- SQL migrations

## Database Design
- services: monitored services and their status
- incidents: service failures and resolution history

## Security
- serviceops_owner: NOLOGIN database owner
- serviceops_app: limited application permissions
- Database credentials are excluded from Git

## Migrations
Initial schema: db/migrations/001_initial_schema.sql

Migrations are executed using an administrative role,
not the application role.

## Integration Testing
Tests use serviceops_test_db, not the production database.

Run integration tests with PGDATABASE=serviceops_test_db.

## Current Limitations
- Migration version tracking is not yet automated.
- Monitoring Worker is not yet implemented.
- Database backup and restore are pending.
