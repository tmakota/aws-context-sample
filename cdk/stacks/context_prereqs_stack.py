from aws_cdk import (
    Aws,
    Stack,
    CfnOutput,
    aws_ec2 as ec2,
    aws_iam as iam,
    aws_glue as glue,
    aws_rds as rds,
)
from constructs import Construct


class ContextPrereqsStack(Stack):
    """Prerequisites for AWS Context: IAM roles and Glue connections."""

    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        vpc: ec2.IVpc,
        rds_security_group: ec2.ISecurityGroup,
        payroll_cluster: rds.IDatabaseCluster,
        payroll_secret_arn: str,
        hr_cluster: rds.IDatabaseCluster,
        hr_secret_arn: str,
        workforce_bucket_arn: str,
        **kwargs,
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # -----------------------------------------------------------
        # 1. IAM Role for Context Ingestion
        # -----------------------------------------------------------
        self.ingestion_role = iam.Role(
            self,
            "ContextIngestionRole",
            role_name=f"ContextIngestionRole-{Aws.REGION}",
            assumed_by=iam.ServicePrincipal("context.amazonaws.com"),
            managed_policies=[
                iam.ManagedPolicy.from_aws_managed_policy_name(
                    "AmazonRDSReadOnlyAccess"
                ),
                iam.ManagedPolicy.from_aws_managed_policy_name(
                    "service-role/AWSGlueServiceRole"
                ),
                iam.ManagedPolicy.from_aws_managed_policy_name(
                    "AmazonS3ReadOnlyAccess"
                ),
            ],
        )

        # Allow reading Aurora secrets
        self.ingestion_role.add_to_policy(
            iam.PolicyStatement(
                sid="ReadAuroraSecrets",
                actions=["secretsmanager:GetSecretValue"],
                resources=[payroll_secret_arn, hr_secret_arn],
            )
        )

        # -----------------------------------------------------------
        # 2. IAM Role for Glue Connections
        # -----------------------------------------------------------
        self.glue_connection_role = iam.Role(
            self,
            "GlueConnectionRole",
            assumed_by=iam.ServicePrincipal("glue.amazonaws.com"),
            managed_policies=[
                iam.ManagedPolicy.from_aws_managed_policy_name(
                    "service-role/AWSGlueServiceRole"
                ),
                iam.ManagedPolicy.from_aws_managed_policy_name(
                    "SecretsManagerReadWrite"
                ),
                iam.ManagedPolicy.from_aws_managed_policy_name(
                    "AmazonRDSReadOnlyAccess"
                ),
                iam.ManagedPolicy.from_aws_managed_policy_name(
                    "AmazonEC2FullAccess"
                ),
            ],
        )

        # -----------------------------------------------------------
        # 3. Glue Connection for Payroll Aurora (ConnectionSchemaVersion 2)
        # -----------------------------------------------------------
        private_subnets = vpc.select_subnets(
            subnet_type=ec2.SubnetType.PRIVATE_WITH_EGRESS
        )
        first_subnet = private_subnets.subnets[0]

        self.payroll_connection = glue.CfnConnection(
            self,
            "PayrollGlueConnection",
            catalog_id=Aws.ACCOUNT_ID,
            connection_input=glue.CfnConnection.ConnectionInputProperty(
                name="aurora-payroll",
                description="Glue connection to Payroll Aurora PostgreSQL",
                connection_type="POSTGRESQL",
                connection_properties={
                    "HOST": payroll_cluster.cluster_endpoint.hostname,
                    "PORT": "5432",
                    "DATABASE": "payroll",
                    "ENFORCE_SSL": "true",
                    "ROLE_ARN": self.glue_connection_role.role_arn,
                },
                authentication_configuration=glue.CfnConnection.AuthenticationConfigurationProperty(
                    authentication_type="BASIC",
                    secret_arn=payroll_secret_arn,
                ),
                physical_connection_requirements=glue.CfnConnection.PhysicalConnectionRequirementsProperty(
                    availability_zone=first_subnet.availability_zone,
                    subnet_id=first_subnet.subnet_id,
                    security_group_id_list=[
                        rds_security_group.security_group_id
                    ],
                ),
            ),
        )

        # Ensure connections wait for role to be fully created
        self.payroll_connection.node.add_dependency(self.glue_connection_role.node.default_child)

        # -----------------------------------------------------------
        # 4. Glue Connection for HR Aurora
        # -----------------------------------------------------------
        self.hr_connection = glue.CfnConnection(
            self,
            "HrGlueConnection",
            catalog_id=Aws.ACCOUNT_ID,
            connection_input=glue.CfnConnection.ConnectionInputProperty(
                name="aurora-hr",
                description="Glue connection to HR Aurora PostgreSQL",
                connection_type="POSTGRESQL",
                connection_properties={
                    "HOST": hr_cluster.cluster_endpoint.hostname,
                    "PORT": "5432",
                    "DATABASE": "hr_system",
                    "ENFORCE_SSL": "true",
                    "ROLE_ARN": self.glue_connection_role.role_arn,
                },
                authentication_configuration=glue.CfnConnection.AuthenticationConfigurationProperty(
                    authentication_type="BASIC",
                    secret_arn=hr_secret_arn,
                ),
                physical_connection_requirements=glue.CfnConnection.PhysicalConnectionRequirementsProperty(
                    availability_zone=first_subnet.availability_zone,
                    subnet_id=first_subnet.subnet_id,
                    security_group_id_list=[
                        rds_security_group.security_group_id
                    ],
                ),
            ),
        )

        self.hr_connection.node.add_dependency(self.glue_connection_role.node.default_child)

        # -----------------------------------------------------------
        # 5. Outputs
        # -----------------------------------------------------------
        CfnOutput(
            self,
            "IngestionRoleArn",
            value=self.ingestion_role.role_arn,
            description="IAM role ARN for Context ingestion",
        )

        CfnOutput(
            self,
            "GlueConnectionRoleArn",
            value=self.glue_connection_role.role_arn,
            description="IAM role ARN for Glue connections",
        )

        CfnOutput(
            self,
            "PayrollGlueConnectionName",
            value="aurora-payroll",
            description="Glue connection name for Payroll Aurora",
        )

        CfnOutput(
            self,
            "HrGlueConnectionName",
            value="aurora-hr",
            description="Glue connection name for HR Aurora",
        )

        CfnOutput(
            self,
            "PayrollClusterArn",
            value=payroll_cluster.cluster_arn,
            description="Payroll Aurora cluster ARN",
        )

        CfnOutput(
            self,
            "HrClusterArn",
            value=hr_cluster.cluster_arn,
            description="HR Aurora cluster ARN",
        )
