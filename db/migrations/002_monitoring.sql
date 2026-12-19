SET LOCAL ROLE serviceops_owner;

ALTER TABLE serviceops.services
    ADD COLUMN last_checked_at TIMESTAMPTZ,

    ADD COLUMN last_response_ms INTEGER
        CHECK (last_response_ms >= 0),

    ADD COLUMN last_http_status INTEGER
        CHECK (last_http_status BETWEEN 100 AND 599),

    ADD COLUMN consecutive_failures INTEGER NOT NULL
        DEFAULT 0 CHECK (consecutive_failures >= 0);

ALTER TABLE serviceops.incidents
    ADD COLUMN source VARCHAR(20) NOT NULL
        DEFAULT 'manual'
        CHECK (source IN ('manual', 'monitor'));

CREATE UNIQUE INDEX idx_incidents_open_monitor
    ON serviceops.incidents(service_id)
    WHERE status = 'open' AND source = 'monitor';
