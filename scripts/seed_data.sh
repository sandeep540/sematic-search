#!/usr/bin/env bash
set -euo pipefail

echo "Loading synthetic retail PLM data into ${POSTGRES_DB}..."
psql \
  --username "${POSTGRES_USER}" \
  --dbname "${POSTGRES_DB}" \
  --set ON_ERROR_STOP=1 \
  --file /seed_data.sql
echo "Synthetic data loaded."
