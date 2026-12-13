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

        self.db_instance = rds.DatabaseInstance(
            self,
            "PayrollDb",
            engine=rds.DatabaseInstanceEngine.postgres(
                version=rds.PostgresEngineVersion.VER_16,
            ),
            instance_type=ec2.InstanceType.of(
                ec2.InstanceClass.BURSTABLE3,
                ec2.InstanceSize.MICRO,
            ),
            vpc=vpc,
            vpc_subnets=ec2.SubnetSelection(
                subnet_type=ec2.SubnetType.PRIVATE_WITH_EGRESS,
            ),
            security_groups=[rds_security_group],
            database_name="payroll",
            credentials=rds.Credentials.from_generated_secret("payroll_admin"),
            multi_az=False,
            deletion_protection=False,
            removal_policy=RemovalPolicy.DESTROY,
        )

        CfnOutput(
            self,
            "PayrollDbEndpoint",
            value=self.db_instance.db_instance_endpoint_address,
            description="Payroll RDS endpoint",
        )

        CfnOutput(
            self,
            "PayrollDbPort",
            value=self.db_instance.db_instance_endpoint_port,
            description="Payroll RDS port",
        )

        CfnOutput(
            self,
            "PayrollDbSecretArn",
            value=self.db_instance.secret.secret_arn,
            description="Payroll RDS credentials secret ARN",
        )
