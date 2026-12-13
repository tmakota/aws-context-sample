#!/bin/bash
# Port forward PostgreSQL (payroll DB) through SSM Session Manager
# Usage: ./port_forward_payroll.sh
#
# After running, connect locally with:
#   psql -h localhost -p 15432 -U payroll_admin -d payroll
#
# Prerequisites:
#   - AWS CLI v2 with Session Manager plugin installed
#   - Valid AWS credentials configured

set -euo pipefail

BASTION_STACK=${1:-aws-context-sample-bastion-dev}
PAYROLL_STACK=${2:-aws-context-sample-payroll-dev}
LOCAL_PORT=${3:-15432}

echo "Fetching bastion instance ID..."
INSTANCE_ID=$(aws cloudformation describe-stacks \
  --stack-name "$BASTION_STACK" \
  --query "Stacks[0].Outputs[?OutputKey=='BastionInstanceId'].OutputValue" \
  --output text)

if [ -z "$INSTANCE_ID" ] || [ "$INSTANCE_ID" = "None" ]; then
    echo "Error: Could not find BastionInstanceId output in stack ${BASTION_STACK}."
    exit 1
fi

echo "Fetching payroll DB endpoint..."
PAYROLL_HOST=$(aws cloudformation describe-stacks \
  --stack-name "$PAYROLL_STACK" \
  --query "Stacks[0].Outputs[?OutputKey=='PayrollDbEndpoint'].OutputValue" \
  --output text)

if [ -z "$PAYROLL_HOST" ] || [ "$PAYROLL_HOST" = "None" ]; then
    echo "Error: Could not find PayrollDbEndpoint output in stack ${PAYROLL_STACK}."
    exit 1
fi

echo "Port forwarding PostgreSQL ($PAYROLL_HOST:5432) to localhost:${LOCAL_PORT}"
echo "Connect with: psql -h localhost -p ${LOCAL_PORT} -U payroll_admin -d payroll"
echo ""
aws ssm start-session \
  --target "$INSTANCE_ID" \
  --document-name AWS-StartPortForwardingSessionToRemoteHost \
  --parameters "{\"host\":[\"$PAYROLL_HOST\"],\"portNumber\":[\"5432\"],\"localPortNumber\":[\"${LOCAL_PORT}\"]}"
