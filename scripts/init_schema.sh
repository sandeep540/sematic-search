#!/usr/bin/env bash
set -euo pipefail

echo "Loading schema into ${POSTGRES_DB}..."
psql \
  --username "${POSTGRES_USER}" \
  --dbname "${POSTGRES_DB}" \
  --set ON_ERROR_STOP=1 \
  --file /schema.sql
echo "Schema loaded."
