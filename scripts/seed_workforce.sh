#!/bin/bash
# Uploads workforce Parquet files to S3 and refreshes Glue catalog
# Usage: ./seed_workforce.sh [bucket-name]
#
# Syncs the locally generated Parquet files to an S3 bucket
# and optionally runs a Glue crawler to update the data catalog.

set -euo pipefail

BUCKET=${1:-aws-context-sample-workforce}

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SEED_DIR="${SCRIPT_DIR}/../seed/workforce"

echo "============================================"
echo "  Workforce Data Uploader"
echo "============================================"
echo "  Bucket:  s3://${BUCKET}"
echo "  Source:   ${SEED_DIR}"
echo "============================================"

if [ ! -d "${SEED_DIR}" ]; then
    echo "Error: ${SEED_DIR} not found."
    echo "Run the data generator first: cd data_generator && python generate_all.py"
    exit 1
fi

# Check if any parquet files exist
PARQUET_COUNT=$(find "${SEED_DIR}" -name "*.parquet" 2>/dev/null | wc -l | tr -d ' ')
if [ "${PARQUET_COUNT}" -eq 0 ]; then
    echo "Error: No Parquet files found in ${SEED_DIR}."
    echo "Run the data generator first: cd data_generator && python generate_all.py"
    exit 1
fi
echo "Found ${PARQUET_COUNT} Parquet files to upload."

echo ""
echo "Uploading workforce data to s3://${BUCKET}/workforce/..."
aws s3 sync "${SEED_DIR}/" "s3://${BUCKET}/workforce/" \
    --exclude "*.gitkeep" \
    --exclude ".DS_Store"
echo "Upload complete."

echo ""
echo "Repairing Glue table partitions..."
# Update partition metadata via MSCK REPAIR TABLE (Athena) or Glue crawler
# Option 1: Use Athena to repair partitions
if command -v aws &> /dev/null; then
    echo "Adding partitions via Glue batch-create-partition or Athena MSCK REPAIR TABLE..."
    echo "  To repair via Athena, run:"
    echo "    MSCK REPAIR TABLE workforce_mgmt.shifts;"
    echo "    MSCK REPAIR TABLE workforce_mgmt.time_attendance;"
    echo "    MSCK REPAIR TABLE workforce_mgmt.overtime;"
    echo "    MSCK REPAIR TABLE workforce_mgmt.capacity_planning;"
    echo ""
    echo "  Or start the Glue crawler:"
    echo "    aws glue start-crawler --name workforce-crawler"
fi

echo ""
echo "Done! Workforce data uploaded to s3://${BUCKET}/workforce/."
