from aws_cdk import (
    Stack,
    RemovalPolicy,
    CfnOutput,
    aws_ec2 as ec2,
    aws_rds as rds,
)
from constructs import Construct


class PayrollStack(Stack):
    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        vpc: ec2.IVpc,
        rds_security_group: ec2.ISecurityGroup,
        **kwargs,
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)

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

        CfnOutput(
            self,
            "PayrollDbEndpoint",
            value=self.db_cluster.cluster_endpoint.hostname,
            description="Payroll Aurora PostgreSQL endpoint",
        )

        CfnOutput(
            self,
            "PayrollDbPort",
            value=str(self.db_cluster.cluster_endpoint.port),
            description="Payroll Aurora PostgreSQL port",
        )

        CfnOutput(
            self,
            "PayrollDbSecretArn",
            value=self.db_cluster.secret.secret_arn,
            description="Payroll Aurora credentials secret ARN",
        )
