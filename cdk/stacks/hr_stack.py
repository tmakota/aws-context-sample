from aws_cdk import (
    Stack,
    RemovalPolicy,
    CfnOutput,
    aws_ec2 as ec2,
    aws_rds as rds,
)
from constructs import Construct


class HrStack(Stack):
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
            "HrDb",
            engine=rds.DatabaseInstanceEngine.mysql(
                version=rds.MysqlEngineVersion.VER_8_0,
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
            database_name="hr_system",
            credentials=rds.Credentials.from_generated_secret("hr_admin"),
            multi_az=False,
            deletion_protection=False,
            removal_policy=RemovalPolicy.DESTROY,
        )

        CfnOutput(
            self,
            "HrDbEndpoint",
            value=self.db_instance.db_instance_endpoint_address,
            description="HR RDS endpoint",
        )

        CfnOutput(
            self,
            "HrDbPort",
            value=self.db_instance.db_instance_endpoint_port,
            description="HR RDS port",
        )

        CfnOutput(
            self,
            "HrDbSecretArn",
            value=self.db_instance.secret.secret_arn,
            description="HR RDS credentials secret ARN",
        )
