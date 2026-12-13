#!/bin/bash
# Start an SSM Session Manager session to the bastion host
# Usage: ./connect_bastion.sh
#
# Prerequisites:
#   - AWS CLI v2 with Session Manager plugin installed
#   - Valid AWS credentials configured

set -euo pipefail

STACK_NAME=${1:-aws-context-sample-bastion-dev}

echo "Fetching bastion instance ID from stack: ${STACK_NAME}..."
INSTANCE_ID=$(aws cloudformation describe-stacks \
  --stack-name "$STACK_NAME" \
  --query "Stacks[0].Outputs[?OutputKey=='BastionInstanceId'].OutputValue" \
  --output text)

if [ -z "$INSTANCE_ID" ] || [ "$INSTANCE_ID" = "None" ]; then
    echo "Error: Could not find BastionInstanceId output in stack ${STACK_NAME}."
    exit 1
fi

echo "Connecting to bastion: $INSTANCE_ID"
aws ssm start-session --target "$INSTANCE_ID"
