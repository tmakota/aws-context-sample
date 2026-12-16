from aws_cdk import (
    Stack,
    Aws,
    RemovalPolicy,
    CfnOutput,
    aws_ec2 as ec2,
    aws_iam as iam,
    aws_rds as rds,
    aws_glue as glue,
)
from constructs import Construct


class PayrollStack(Stack):
    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        vpc: ec2.IVpc,
        rds_security_group: ec2.ISecurityGroup,
        glue_connection_role: iam.IRole,
        **kwargs,
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # Aurora PostgreSQL cluster
        self.db_cluster = rds.DatabaseCluster(
            self,
            "PayrollAuroraCluster",
            engine=rds.DatabaseClusterEngine.aurora_postgres(
                version=rds.AuroraPostgresEngineVersion.VER_17_4,
            ),
            serverless_v2_min_capacity=0.5,
            serverless_v2_max_capacity=2,
            writer=rds.ClusterInstance.serverless_v2("writer"),
            vpc=vpc,
            vpc_subnets=ec2.SubnetSelection(
                subnet_type=ec2.SubnetType.PRIVATE_WITH_EGRESS,
            ),
            security_groups=[rds_security_group],
            default_database_name="payroll",
            credentials=rds.Credentials.from_generated_secret("payroll_admin"),
            deletion_protection=False,
            removal_policy=RemovalPolicy.DESTROY,
        )

        # Glue connection to this Aurora database
        private_subnets = vpc.select_subnets(subnet_type=ec2.SubnetType.PRIVATE_WITH_EGRESS)
        first_subnet = private_subnets.subnets[0]

        self.glue_connection = glue.CfnConnection(
            self,
            "PayrollGlueConnection",
            catalog_id=Aws.ACCOUNT_ID,
            connection_input=glue.CfnConnection.ConnectionInputProperty(
                name="aurora-payroll",
                description="Glue connection to Payroll Aurora PostgreSQL",
                connection_type="POSTGRESQL",
                connection_properties={
                    "HOST": self.db_cluster.cluster_endpoint.hostname,
                    "PORT": "5432",
                    "DATABASE": "payroll",
                    "ENFORCE_SSL": "true",
                    "ROLE_ARN": glue_connection_role.role_arn,
                },
                authentication_configuration=glue.CfnConnection.AuthenticationConfigurationProperty(
                    authentication_type="BASIC",
                    secret_arn=self.db_cluster.secret.secret_arn,
                ),
                physical_connection_requirements=glue.CfnConnection.PhysicalConnectionRequirementsProperty(
                    availability_zone=first_subnet.availability_zone,
                    subnet_id=first_subnet.subnet_id,
                    security_group_id_list=[rds_security_group.security_group_id],
                ),
            ),
        )

        CfnOutput(self, "PayrollDbEndpoint", value=self.db_cluster.cluster_endpoint.hostname)
        CfnOutput(self, "PayrollDbPort", value=str(self.db_cluster.cluster_endpoint.port))
        CfnOutput(self, "PayrollDbSecretArn", value=self.db_cluster.secret.secret_arn)
        CfnOutput(self, "PayrollGlueConnectionName", value="aurora-payroll")
        CfnOutput(self, "PayrollClusterArn", value=self.db_cluster.cluster_arn)
