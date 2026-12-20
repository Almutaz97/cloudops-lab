#!/usr/bin/env bash

set -euo pipefail

database="${1:?Usage: migrate-db.sh DATABASE}"
mode="${2:-local}"

project_dir="$(cd "$(dirname "$0")/.." && pwd)"

sql_file=$(mktemp)

trap 'rm -f -- "$sql_file"' EXIT

{
    cat <<'SQL'
SET LOCAL ROLE serviceops_owner;

CREATE TABLE IF NOT EXISTS serviceops.schema_migrations (
    version TEXT PRIMARY KEY,
    applied_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

REVOKE ALL ON serviceops.schema_migrations FROM serviceops_app;

LOCK TABLE serviceops.schema_migrations
IN EXCLUSIVE MODE;
SQL

    for file in "$project_dir"/db/migrations/*.sql; do
        version="$(basename "$file")"

        [[ "$version" =~ ^[0-9]+_[a-zA-Z0-9_]+\.sql$ ]] || exit 1

        printf "SELECT NOT EXISTS (SELECT 1 FROM serviceops.schema_migrations WHERE version = '%s') AS pending \\gset\n" "$version"

        echo '\if :pending'

        cat "$file"

        printf "\nINSERT INTO serviceops.schema_migrations (version) VALUES ('%s');\n" "$version"

        echo '\endif'
    done

} > "$sql_file"

case "$mode" in
    local)
        (
            cd /tmp

            sudo -u postgres psql -X \
                -v ON_ERROR_STOP=1 \
                --single-transaction \
                -d "$database" -f -
        ) < "$sql_file"
        ;;

    container)
        psql -X \
            -U "${POSTGRES_USER:-postgres}" \
            -v ON_ERROR_STOP=1 \
            --single-transaction \
            -d "$database" -f - < "$sql_file"
        ;;

    *)
        echo "Invalid migration mode" >&2
        exit 1
        ;;
esac
