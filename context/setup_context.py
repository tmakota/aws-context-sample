#!/usr/bin/env python3
"""
Setup AWS Context: create connection, ontology, and agent context.

Reads CDK stack outputs from CloudFormation, then uses the boto3 Context
client to create the enterprise data model for natural language querying.

Usage:
    python setup_context.py [--region us-east-1]
"""

import argparse
import json
import sys
import time
from pathlib import Path

import boto3


def get_stack_output(cfn, stack_name, key):
    resp = cfn.describe_stacks(StackName=stack_name)
    for o in resp["Stacks"][0].get("Outputs", []):
        if o["OutputKey"] == key:
            return o["OutputValue"]
    return None


def find_existing(ctx, list_method, name_field="name", target_name=None):
    """Check if a resource already exists by name."""
    try:
        paginator = ctx.get_paginator(list_method)
        for page in paginator.paginate():
            for item_key in page:
                if isinstance(page.get('items', []), list):
                    for item in page.get('items', []):
                        if item.get(name_field) == target_name:
                            return item
    except Exception:
        pass
    # Try non-paginated
    try:
        method = getattr(ctx, list_method)
        resp = method()
        for key in resp:
            if isinstance(resp.get('items', []), list):
                for item in resp.get('items', []):
                    if item.get(name_field) == target_name:
                        return item
    except Exception:
        pass
    return None


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--region", default="us-east-1")
    args = parser.parse_args()

    region = args.region
    account = boto3.client("sts").get_caller_identity()["Account"]

    cfn = boto3.client("cloudformation", region_name=region)
    ctx = boto3.client("context", region_name=region)

    print(f"Region: {region} | Account: {account}")
    print("=" * 60)

    # ── 1. Read CDK outputs ──────────────────────────────────
    print("\n[1/5] Reading CDK stack outputs...")

    ingestion_role = get_stack_output(cfn, "aws-context-sample-context-prereqs-dev", "IngestionRoleArn")
    payroll_conn = get_stack_output(cfn, "aws-context-sample-context-prereqs-dev", "PayrollGlueConnectionName")
    hr_conn = get_stack_output(cfn, "aws-context-sample-context-prereqs-dev", "HrGlueConnectionName")
    payroll_cluster_arn = get_stack_output(cfn, "aws-context-sample-context-prereqs-dev", "PayrollClusterArn")
    hr_cluster_arn = get_stack_output(cfn, "aws-context-sample-context-prereqs-dev", "HrClusterArn")

    print(f"  Ingestion Role: {ingestion_role}")
    print(f"  Payroll Glue Connection: {payroll_conn}")
    print(f"  HR Glue Connection: {hr_conn}")
    print(f"  Payroll Cluster ARN: {payroll_cluster_arn}")
    print(f"  HR Cluster ARN: {hr_cluster_arn}")

    catalog_arn = f"arn:aws:glue:{region}:{account}:catalog"
    payroll_glue_conn_arn = f"arn:aws:glue:{region}:{account}:connection/{payroll_conn}"
    hr_glue_conn_arn = f"arn:aws:glue:{region}:{account}:connection/{hr_conn}"

    # ── 2. Create Context Connection ─────────────────────────
    print("\n[2/5] Creating Context connection...")

    connection_name = "enterprise-data-connection"
    existing = find_existing(ctx, "list_connections", "name", connection_name)

    if existing:
        connection_id = existing["id"]
        print(f"  Connection already exists: {connection_id}")
    else:
        resp = ctx.create_connection(
            name=connection_name,
            dataSource={
                "type": "GLUE_DATA_CATALOG",
                "location": {"arn": catalog_arn},
            },
            scope={
                "selectors": [
                    # Payroll Aurora database
                    {
                        "path": [
                            {"level": "rdsInstance", "id": payroll_cluster_arn},
                            {"level": "rdsDatabase", "id": "payroll"},
                        ]
                    },
                    # HR Aurora database
                    {
                        "path": [
                            {"level": "rdsInstance", "id": hr_cluster_arn},
                            {"level": "rdsDatabase", "id": "hr_system"},
                        ]
                    },
                    # Workforce Glue database (S3 tables)
                    {
                        "path": [
                            {"level": "glueDatabase", "id": "workforce_mgmt"},
                        ]
                    },
                ]
            },
            glueConnectionMappings=[
                {
                    "path": [
                        {"level": "rdsInstance", "id": payroll_cluster_arn},
                        {"level": "rdsDatabase", "id": "payroll"},
                    ],
                    "glueConnectionArn": payroll_glue_conn_arn,
                },
                {
                    "path": [
                        {"level": "rdsInstance", "id": hr_cluster_arn},
                        {"level": "rdsDatabase", "id": "hr_system"},
                    ],
                    "glueConnectionArn": hr_glue_conn_arn,
                },
            ],
            ingestionConfig={
                "roleArn": ingestion_role,
            },
            publish=True,
        )
        connection_id = resp["id"]
        print(f"  Connection created: {connection_id}")

    # ── 3. Create Ontology ───────────────────────────────────
    print("\n[3/5] Creating ontology...")

    ontology_name = "enterprise-hr-ontology"
    existing_ont = find_existing(ctx, "list_ontologies", "name", ontology_name)

    if existing_ont:
        ontology_id = existing_ont["id"]
        print(f"  Ontology already exists: {ontology_id}")
    else:
        ontology_path = Path(__file__).parent / "ontology.ttl"
        ontology_source = ontology_path.read_text()

        resp = ctx.create_ontology(
            name=ontology_name,
            description="Enterprise HR/Payroll/Workforce ontology mapping employees, departments, payroll, leave, performance, shifts, and skills",
            sourceFormat="TURTLE",
            source=ontology_source,
        )
        ontology_id = resp["id"]
        print(f"  Ontology created: {ontology_id}")

    # ── 4. Create Agent Context ──────────────────────────────
    print("\n[4/5] Creating Agent Context...")

    context_name = "enterprise-context"
    existing_ctx = find_existing(ctx, "list_agent_contexts", "name", context_name)

    if existing_ctx:
        agent_context_id = existing_ctx["id"]
        print(f"  Agent Context already exists: {agent_context_id}")
    else:
        resp = ctx.create_agent_context(
            name=context_name,
            description="Enterprise context connecting payroll, HR, and workforce management data for 1000 employees",
            connectionMappings=[
                {
                    "connectionId": connection_id,
                    "type": "GLUE_DATA_CATALOG",
                },
            ],
        )
        agent_context_id = resp["id"]
        print(f"  Agent Context created: {agent_context_id}")

    # ── 5. Wait for ingestion ────────────────────────────────
    print("\n[5/5] Waiting for ingestion to start...")

    for i in range(12):  # wait up to 2 minutes
        try:
            conn_resp = ctx.get_connection(connectionId=connection_id)
            status = conn_resp.get("status", "UNKNOWN")
            print(f"  Connection status: {status} ({(i+1)*10}s)")
            if status in ("ACTIVE", "COMPLETED", "AVAILABLE"):
                break
        except Exception as e:
            print(f"  Checking... ({e})")
        time.sleep(10)

    # ── Summary ──────────────────────────────────────────────
    print("\n" + "=" * 60)
    print("  AWS Context Setup Complete!")
    print("=" * 60)
    print(f"  Connection ID:     {connection_id}")
    print(f"  Ontology ID:       {ontology_id}")
    print(f"  Agent Context ID:  {agent_context_id}")
    print(f"  MCP Server URL:    https://context-mcp.{region}.api.aws/mcp")
    print()
    print("  To add MCP to Claude Code:")
    print(f"    ./add_mcp.sh {region}")
    print()
    print("  To test with boto3:")
    print(f"    client.agentic_retrieve(agentContextId='{agent_context_id}',")
    print("        retrievalQuery='When is hiring busy season?')")
    print("=" * 60)


if __name__ == "__main__":
    main()
