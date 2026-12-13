# AWS Context — Known Limitations (December 2026)

## Data Source Query Support

AWS Context supports two levels of integration with data sources: **metadata discovery** (schema-only) and **full data retrieval** (can execute SQL and return results). The distinction is critical for building functional agents.

### Full Data Retrieval (GA)
- AWS Glue Data Catalog tables (Hive, Iceberg, Parquet, CSV on S3)
- Amazon S3 Tables
- Amazon Redshift (via Glue connection)
- Amazon DynamoDB (via Glue connection)
- Amazon Aurora PostgreSQL (via Glue connection)
- Amazon RDS for Oracle (via Glue connection)

### Metadata Only — No Data Retrieval (Preview)
- Amazon RDS for PostgreSQL
- Amazon RDS for MySQL
- Amazon RDS for MariaDB
- Amazon RDS for SQL Server
- Amazon Athena (metadata only, GA)

**Impact:** AWS Context currently cannot query standard RDS instances for PostgreSQL, MySQL, MariaDB, or SQL Server. It can discover their schemas but cannot execute SQL against them or return data. Only Aurora PostgreSQL (not standard RDS PostgreSQL) supports full data retrieval. Aurora MySQL is not supported for data retrieval either. Organizations using standard RDS should either migrate to Aurora PostgreSQL or replicate data to S3/Glue for full AWS Context integration.

## Retrieval Limits

- Agentic retrieval returns a maximum of **50 rows** and **20,000 characters** per result. Applications requiring large result sets must rely on SQL aggregation, not raw data dumps.
- Streamed retrieval timeout: **300 seconds**. Non-streamed: **100 seconds**.
- Agents must write efficient aggregation queries rather than SELECT * patterns.

## Account and Service Limits

- Maximum **20 Agent Contexts per AWS account**.
- Maximum **10 ontologies per connection mapping**.
- Context graph size limits are not publicly documented but large-scale deployments may encounter throttling.

## Ontology and Semantic Layer

- **Custom ontology import** supports OWL/RDF Turtle format. No native JSON or YAML ontology definition format.
- Ontology auto-induction from documents is available but produces draft-quality results that require human curation.
- Built-in ontologies (Data, Enterprise, Business Process) cover common patterns but may not map to domain-specific terminology without customization.
- Ontology grounding (linking concepts to physical tables/columns) is manual and requires explicit configuration per source.

## Learning and Feedback

- The **feedback loop** (PutTrace API) is in **Public Preview**, not GA. Behavior may change.
- Learning from user interactions requires explicit trace submission — it is not automatic from query execution alone.
- Curation policies (auto-apply, human review, discard) control what the system learns, but the auto-apply mode may introduce incorrect inferences without human oversight.
- Expert corrections are global per Agent Context — there is no per-user or per-role correction scoping.

## Infrastructure and Integration

- **No CDK L2 constructs** as of December 2026. Infrastructure must be provisioned via CloudFormation, API calls, or CLI.
- **MCP server is AWS-hosted only** — no self-hosted option. Endpoint: `context-mcp.<region>.api.aws/mcp`.
- Available in **3 regions**: us-east-1, us-west-2, eu-west-1.
- **Pricing** is not publicly documented. Likely billed through associated service usage (Glue, Bedrock, Athena).

## Query Quality Considerations

- Answer quality is highly dependent on **metadata quality** — table descriptions, column descriptions, metric definitions, and verified queries significantly improve results.
- Without semantic annotations, AWS Context may misinterpret column names (e.g., `pto_hours` may not be understood as "paid time off" without a description).
- Cross-source joins are limited — AWS Context can follow relationships in the graph but does not perform live cross-database joins. Each SQL query targets a single source.
- Complex analytical questions requiring multi-step reasoning or cross-source correlation may require multiple agent turns rather than a single query.

## Security and Access Control

- AWS Context respects **Lake Formation** fine-grained access controls for Glue tables.
- IAM-scoped — every request is evaluated against the caller's permissions.
- No native row-level security within AWS Context itself — relies on underlying source access controls.
- Secrets for database connections are stored in AWS Secrets Manager but connection management is handled by Glue.
