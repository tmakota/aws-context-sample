#!/bin/bash
# Seeds HR data into RDS MySQL
# Usage: ./seed_hr.sh [host] [port] [username] [database]
#
# Loads the HR schema and seed data into a MySQL instance.
# Defaults assume local development; override for RDS endpoints.

set -euo pipefail

HOST=${1:-localhost}
PORT=${2:-3306}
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
mysql -h "$HOST" -P "$PORT" -u "$USER" -p "$DB" < "${SQL_DIR}/hr_schema.sql"
echo "Schema loaded successfully."

if [ -f "${SEED_DIR}/data.sql" ]; then
    echo ""
    echo "Loading HR data..."
    mysql -h "$HOST" -P "$PORT" -u "$USER" -p "$DB" < "${SEED_DIR}/data.sql"
    echo "Data loaded successfully."
else
    echo ""
    echo "Warning: ${SEED_DIR}/data.sql not found. Skipping data load."
    echo "Run the data generator first: cd data_generator && python generate_all.py"
fi

echo ""
echo "Done! HR data loaded into ${DB}@${HOST}:${PORT}."
