#!/bin/bash
# Add AWS Context MCP server to Claude Code
# Requires: pip install mcp-proxy-for-aws
#
# Usage:
#   bash context/add_mcp.sh [region] [agent_context_id]

set -euo pipefail

REGION=${1:-us-east-1}
AGENT_CONTEXT_ID=${2:-$(python3 -c "
import boto3
client = boto3.client('context', region_name='$REGION')
contexts = client.list_agent_contexts()
if contexts.get('agentContexts'):
    print(contexts['agentContexts'][0]['agentContextId'])
else:
    print('NOT_FOUND')
")}

if [ "$AGENT_CONTEXT_ID" = "NOT_FOUND" ]; then
    echo "ERROR: No agent contexts found. Run setup_context.py first."
    exit 1
fi

echo "Adding AWS Context MCP server..."
echo "Agent Context ID: $AGENT_CONTEXT_ID"
echo "Region: $REGION"

claude mcp add agent-context \
  --env AWS_PROFILE=default \
  --env AWS_REGION=$REGION \
  -- uvx mcp-proxy-for-aws \
  "https://context-mcp.$REGION.api.aws/mcp" \
  --service context-mcp --region $REGION

echo "Done! MCP server added. Test with: claude 'what tables are available in the enterprise context?'"
