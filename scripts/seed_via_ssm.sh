#!/bin/bash
# Master seeding script: seeds all databases via SSM Session Manager
# Usage: ./seed_via_ssm.sh
#
# This script:
#   1. Retrieves RDS credentials from Secrets Manager
#   2. Uploads seed SQL files to a temporary S3 location
#   3. SSMs into the bastion to download and execute SQL against RDS
#   4. Uploads workforce Parquet files to the workforce S3 bucket
#   5. Repairs Glue table partitions via Athena
#
# Prerequisites:
#   - AWS CLI v2 with Session Manager plugin installed
#   - Valid AWS credentials configured
#   - Seed data generated (run: cd data_generator && python generate_all.py)

set -euo pipefail

BASTION_STACK=${1:-aws-context-sample-bastion-dev}
PAYROLL_STACK=${2:-aws-context-sample-payroll-dev}
HR_STACK=${3:-aws-context-sample-hr-dev}
WORKFORCE_STACK=${4:-aws-context-sample-workforce-dev}

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SQL_DIR="${SCRIPT_DIR}/../sql"
SEED_DIR="${SCRIPT_DIR}/../seed"

echo "============================================"
echo "  Master Data Seeder (via SSM)"
echo "============================================"

# --- Fetch stack outputs ---
echo ""
echo "[1/7] Fetching stack outputs..."

INSTANCE_ID=$(aws cloudformation describe-stacks \
  --stack-name "$BASTION_STACK" \
  --query "Stacks[0].Outputs[?OutputKey=='BastionInstanceId'].OutputValue" \
  --output text)
echo "  Bastion Instance: $INSTANCE_ID"

PAYROLL_HOST=$(aws cloudformation describe-stacks \
  --stack-name "$PAYROLL_STACK" \
  --query "Stacks[0].Outputs[?OutputKey=='PayrollDbEndpoint'].OutputValue" \
  --output text)
echo "  Payroll DB Host:  $PAYROLL_HOST"

PAYROLL_SECRET_ARN=$(aws cloudformation describe-stacks \
  --stack-name "$PAYROLL_STACK" \
  --query "Stacks[0].Outputs[?OutputKey=='PayrollDbSecretArn'].OutputValue" \
  --output text)

HR_HOST=$(aws cloudformation describe-stacks \
  --stack-name "$HR_STACK" \
  --query "Stacks[0].Outputs[?OutputKey=='HrDbEndpoint'].OutputValue" \
  --output text)
echo "  HR DB Host:       $HR_HOST"

HR_SECRET_ARN=$(aws cloudformation describe-stacks \
  --stack-name "$HR_STACK" \
  --query "Stacks[0].Outputs[?OutputKey=='HrDbSecretArn'].OutputValue" \
  --output text)

# --- Retrieve RDS credentials from Secrets Manager ---
echo ""
echo "[2/7] Retrieving RDS credentials from Secrets Manager..."

PAYROLL_SECRET=$(aws secretsmanager get-secret-value \
  --secret-id "$PAYROLL_SECRET_ARN" \
  --query "SecretString" \
  --output text)
PAYROLL_USER=$(echo "$PAYROLL_SECRET" | python3 -c "import sys,json; print(json.load(sys.stdin)['username'])")
PAYROLL_PASS=$(echo "$PAYROLL_SECRET" | python3 -c "import sys,json; print(json.load(sys.stdin)['password'])")
echo "  Payroll credentials retrieved."

HR_SECRET=$(aws secretsmanager get-secret-value \
  --secret-id "$HR_SECRET_ARN" \
  --query "SecretString" \
  --output text)
HR_USER=$(echo "$HR_SECRET" | python3 -c "import sys,json; print(json.load(sys.stdin)['username'])")
HR_PASS=$(echo "$HR_SECRET" | python3 -c "import sys,json; print(json.load(sys.stdin)['password'])")
echo "  HR credentials retrieved."

# --- Upload seed SQL files to S3 (temporary) ---
echo ""
echo "[3/7] Uploading seed files to S3..."

AWS_ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
TEMP_BUCKET="aws-context-sample-workforce-${AWS_ACCOUNT_ID}"
TEMP_PREFIX="tmp/seed"

# Upload schema files
if [ -f "${SQL_DIR}/payroll_schema.sql" ]; then
    aws s3 cp "${SQL_DIR}/payroll_schema.sql" "s3://${TEMP_BUCKET}/${TEMP_PREFIX}/payroll_schema.sql"
fi
if [ -f "${SEED_DIR}/payroll/data.sql" ]; then
    aws s3 cp "${SEED_DIR}/payroll/data.sql" "s3://${TEMP_BUCKET}/${TEMP_PREFIX}/payroll_data.sql"
fi
if [ -f "${SQL_DIR}/hr_schema.sql" ]; then
    aws s3 cp "${SQL_DIR}/hr_schema.sql" "s3://${TEMP_BUCKET}/${TEMP_PREFIX}/hr_schema.sql"
fi
if [ -f "${SEED_DIR}/hr/data.sql" ]; then
    aws s3 cp "${SEED_DIR}/hr/data.sql" "s3://${TEMP_BUCKET}/${TEMP_PREFIX}/hr_data.sql"
fi
echo "  Seed files uploaded."

# --- Seed Payroll DB (PostgreSQL) via SSM ---
echo ""
echo "[4/7] Seeding Payroll database (PostgreSQL) via SSM..."

PAYROLL_CMD_ID=$(aws ssm send-command \
  --instance-ids "$INSTANCE_ID" \
  --document-name "AWS-RunShellScript" \
  --comment "Seed payroll database" \
  --parameters commands="[
    \"set -e\",
    \"export PGPASSWORD='${PAYROLL_PASS}'\",
    \"aws s3 cp s3://${TEMP_BUCKET}/${TEMP_PREFIX}/payroll_schema.sql /tmp/payroll_schema.sql || true\",
    \"aws s3 cp s3://${TEMP_BUCKET}/${TEMP_PREFIX}/payroll_data.sql /tmp/payroll_data.sql || true\",
    \"if [ -f /tmp/payroll_schema.sql ]; then psql -h ${PAYROLL_HOST} -p 5432 -U ${PAYROLL_USER} -d payroll -f /tmp/payroll_schema.sql; fi\",
    \"if [ -f /tmp/payroll_data.sql ]; then psql -h ${PAYROLL_HOST} -p 5432 -U ${PAYROLL_USER} -d payroll -f /tmp/payroll_data.sql; fi\",
    \"rm -f /tmp/payroll_schema.sql /tmp/payroll_data.sql\"
  ]" \
  --output text --query "Command.CommandId")
echo "  Payroll seed command sent: $PAYROLL_CMD_ID"

# --- Seed HR DB (Aurora PostgreSQL) via SSM ---
echo ""
echo "[5/7] Seeding HR database (Aurora PostgreSQL) via SSM..."

HR_CMD_ID=$(aws ssm send-command \
  --instance-ids "$INSTANCE_ID" \
  --document-name "AWS-RunShellScript" \
  --comment "Seed HR database" \
  --timeout-seconds 300 \
  --parameters commands="[
    \"set -e\",
    \"aws s3 cp s3://${TEMP_BUCKET}/${TEMP_PREFIX}/hr_schema.sql /tmp/hr_schema.sql || true\",
    \"aws s3 cp s3://${TEMP_BUCKET}/${TEMP_PREFIX}/hr_data.sql /tmp/hr_data.sql || true\",
    \"export PGPASSWORD='${HR_PASS}'\",
    \"if [ -f /tmp/hr_schema.sql ]; then psql -h ${HR_HOST} -p 5432 -U ${HR_USER} -d hr_system -f /tmp/hr_schema.sql; fi\",
    \"if [ -f /tmp/hr_data.sql ]; then psql -h ${HR_HOST} -p 5432 -U ${HR_USER} -d hr_system -f /tmp/hr_data.sql; fi\",
    \"rm -f /tmp/hr_schema.sql /tmp/hr_data.sql\"
  ]" \
  --output text --query "Command.CommandId")
echo "  HR seed command sent: $HR_CMD_ID"

# --- Wait for SSM commands to complete ---
echo ""
echo "[6/7] Waiting for SSM commands to complete..."

echo "  Waiting for payroll seed..."
aws ssm wait command-executed \
  --command-id "$PAYROLL_CMD_ID" \
  --instance-id "$INSTANCE_ID" 2>/dev/null || true
PAYROLL_STATUS=$(aws ssm get-command-invocation \
  --command-id "$PAYROLL_CMD_ID" \
  --instance-id "$INSTANCE_ID" \
  --query "Status" --output text)
echo "  Payroll seed status: $PAYROLL_STATUS"

echo "  Waiting for HR seed..."
aws ssm wait command-executed \
  --command-id "$HR_CMD_ID" \
  --instance-id "$INSTANCE_ID" 2>/dev/null || true
HR_STATUS=$(aws ssm get-command-invocation \
  --command-id "$HR_CMD_ID" \
  --instance-id "$INSTANCE_ID" \
  --query "Status" --output text)
echo "  HR seed status: $HR_STATUS"

# --- Upload workforce Parquet to S3 and repair Glue partitions ---
echo ""
echo "[7/7] Uploading workforce data and repairing Glue partitions..."

WORKFORCE_SEED_DIR="${SEED_DIR}/workforce"
if [ -d "$WORKFORCE_SEED_DIR" ]; then
    PARQUET_COUNT=$(find "${WORKFORCE_SEED_DIR}" -name "*.parquet" 2>/dev/null | wc -l | tr -d ' ')
    if [ "${PARQUET_COUNT}" -gt 0 ]; then
        echo "  Uploading ${PARQUET_COUNT} Parquet files..."
        aws s3 sync "${WORKFORCE_SEED_DIR}/" "s3://${TEMP_BUCKET}/workforce/" \
            --exclude "*.gitkeep" \
            --exclude ".DS_Store"
        echo "  Upload complete."
    else
        echo "  Warning: No Parquet files found in ${WORKFORCE_SEED_DIR}."
    fi
else
    echo "  Warning: ${WORKFORCE_SEED_DIR} not found. Skipping workforce upload."
fi

# Repair Glue partitions via Athena
echo "  Repairing Glue table partitions via Athena..."
ATHENA_OUTPUT="s3://${TEMP_BUCKET}/tmp/athena-results/"
TABLES=("shifts" "time_attendance" "overtime" "capacity_planning")
for TABLE in "${TABLES[@]}"; do
    echo "    MSCK REPAIR TABLE workforce_mgmt.${TABLE}..."
    QUERY_ID=$(aws athena start-query-execution \
      --query-string "MSCK REPAIR TABLE workforce_mgmt.${TABLE}" \
      --result-configuration "OutputLocation=${ATHENA_OUTPUT}" \
      --query "QueryExecutionId" --output text)
    # Wait for query to complete
    aws athena wait query-execution-complete \
      --query-execution-id "$QUERY_ID" 2>/dev/null || true
done
echo "  Partition repair complete."

# --- Cleanup temp S3 files ---
echo ""
echo "Cleaning up temporary S3 files..."
aws s3 rm "s3://${TEMP_BUCKET}/${TEMP_PREFIX}/" --recursive
echo "Cleanup complete."

echo ""
echo "============================================"
echo "  Seeding Complete!"
echo "============================================"
echo "  Payroll (PostgreSQL): $PAYROLL_STATUS"
echo "  HR (MySQL):           $HR_STATUS"
echo "  Workforce (S3/Glue):  Uploaded"
echo "============================================"
