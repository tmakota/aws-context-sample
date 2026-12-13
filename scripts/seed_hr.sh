#!/bin/bash
# Seeds HR data into Aurora PostgreSQL
# Usage: ./seed_hr.sh [host] [port] [username] [database]
#
# Loads the HR schema and seed data into a PostgreSQL instance.
# Defaults assume local development; override for Aurora endpoints.

set -euo pipefail

HOST=${1:-localhost}
PORT=${2:-5432}
USER=${3:-hr_admin}
DB=${4:-hr_system}

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SQL_DIR="${SCRIPT_DIR}/../sql"
SEED_DIR="${SCRIPT_DIR}/../seed/hr"

echo "============================================"
echo "  HR Database Seeder"
echo "============================================"
echo "  Host:     ${HOST}"
echo "  Port:     ${PORT}"
echo "  User:     ${USER}"
echo "  Database: ${DB}"
echo "============================================"

if [ ! -f "${SQL_DIR}/hr_schema.sql" ]; then
    echo "Error: ${SQL_DIR}/hr_schema.sql not found."
    exit 1
fi

echo ""
echo "Loading HR schema..."
PGPASSWORD=$PGPASSWORD psql -h "$HOST" -p "$PORT" -U "$USER" -d "$DB" -f "${SQL_DIR}/hr_schema.sql"
echo "Schema loaded successfully."

if [ -f "${SEED_DIR}/data.sql" ]; then
    echo ""
    echo "Loading HR data..."
    PGPASSWORD=$PGPASSWORD psql -h "$HOST" -p "$PORT" -U "$USER" -d "$DB" -f "${SEED_DIR}/data.sql"
    echo "Data loaded successfully."
else
    echo ""
    echo "Warning: ${SEED_DIR}/data.sql not found. Skipping data load."
    echo "Run the data generator first: cd data_generator && python generate_all.py"
fi

echo ""
echo "Done! HR data loaded into ${DB}@${HOST}:${PORT}."
