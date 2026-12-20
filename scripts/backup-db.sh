#!/usr/bin/env bash

set -euo pipefail
umask 077

mode="${1:-local}"

project_dir="$(cd "$(dirname "$0")/.." && pwd)"
backup_dir="$HOME/serviceops-backups"

mkdir -p -m 700 "$backup_dir"

backup="$backup_dir/serviceops-${mode}-$(date +%Y%m%d-%H%M%S)-$$.dump"

tmp=$(mktemp "$backup_dir/.backup-XXXXXXXX")

trap 'rm -f -- "$tmp"' EXIT

case "$mode" in
    local)
        (cd /tmp && sudo -u postgres pg_dump -Fc -d serviceops_db) > "$tmp"
        pg_restore --list "$tmp" > /dev/null
        ;;

    container)
        cd "$project_dir"

        docker compose --env-file .env.compose exec -T db \
            pg_dump -U postgres -Fc -d serviceops_db > "$tmp"

        docker compose --env-file .env.compose exec -T db \
            pg_restore --list < "$tmp" > /dev/null
        ;;

    *)
        echo "Usage: backup-db.sh [local|container]" >&2
        exit 1
        ;;
esac

mv -- "$tmp" "$backup"

echo "Backup completed successfully" >&2

printf '%s\n' "$backup"
