#!/bin/bash
# Port forward MySQL (HR DB) through SSM Session Manager
# Usage: ./port_forward_hr.sh
#
# After running, connect locally with:
#   mysql -h 127.0.0.1 -P 13306 -u hr_admin -p hr_system
#
# Prerequisites:
#   - AWS CLI v2 with Session Manager plugin installed
#   - Valid AWS credentials configured

set -euo pipefail

BASTION_STACK=${1:-aws-context-sample-bastion-dev}
HR_STACK=${2:-aws-context-sample-hr-dev}
LOCAL_PORT=${3:-13306}

echo "Fetching bastion instance ID..."
INSTANCE_ID=$(aws cloudformation describe-stacks \
  --stack-name "$BASTION_STACK" \
  --query "Stacks[0].Outputs[?OutputKey=='BastionInstanceId'].OutputValue" \
  --output text)

if [ -z "$INSTANCE_ID" ] || [ "$INSTANCE_ID" = "None" ]; then
    echo "Error: Could not find BastionInstanceId output in stack ${BASTION_STACK}."
    exit 1
fi

echo "Fetching HR DB endpoint..."
HR_HOST=$(aws cloudformation describe-stacks \
  --stack-name "$HR_STACK" \
  --query "Stacks[0].Outputs[?OutputKey=='HrDbEndpoint'].OutputValue" \
  --output text)

if [ -z "$HR_HOST" ] || [ "$HR_HOST" = "None" ]; then
    echo "Error: Could not find HrDbEndpoint output in stack ${HR_STACK}."
    exit 1
fi

echo "Port forwarding MySQL ($HR_HOST:3306) to localhost:${LOCAL_PORT}"
echo "Connect with: mysql -h 127.0.0.1 -P ${LOCAL_PORT} -u hr_admin -p hr_system"
echo ""
aws ssm start-session \
  --target "$INSTANCE_ID" \
  --document-name AWS-StartPortForwardingSessionToRemoteHost \
  --parameters "{\"host\":[\"$HR_HOST\"],\"portNumber\":[\"3306\"],\"localPortNumber\":[\"${LOCAL_PORT}\"]}"
