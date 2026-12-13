from aws_cdk import (
    Stack,
    CfnOutput,
    aws_ec2 as ec2,
    aws_iam as iam,
)
from constructs import Construct


class BastionStack(Stack):
    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        vpc: ec2.IVpc,
        rds_security_group: ec2.ISecurityGroup,
        **kwargs,
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # Security group for the bastion host
        bastion_sg = ec2.SecurityGroup(
            self,
            "BastionSecurityGroup",
            vpc=vpc,
            description="Security group for bastion host (SSM Session Manager)",
            allow_all_outbound=True,
        )

        # Allow bastion to reach RDS — use CfnSecurityGroupIngress to avoid circular dependency
        ec2.CfnSecurityGroupIngress(
            self,
            "BastionToRdsPostgres",
            ip_protocol="tcp",
            from_port=5432,
            to_port=5432,
            group_id=rds_security_group.security_group_id,
            source_security_group_id=bastion_sg.security_group_id,
            description="Allow PostgreSQL from bastion",
        )
        ec2.CfnSecurityGroupIngress(
            self,
            "BastionToRdsMysql",
            ip_protocol="tcp",
            from_port=3306,
            to_port=3306,
            group_id=rds_security_group.security_group_id,
            source_security_group_id=bastion_sg.security_group_id,
            description="Allow MySQL from bastion",
        )

        # IAM role with SSM and S3 read access
        role = iam.Role(
            self,
            "BastionRole",
            assumed_by=iam.ServicePrincipal("ec2.amazonaws.com"),
            managed_policies=[
                iam.ManagedPolicy.from_aws_managed_policy_name(
                    "AmazonSSMManagedInstanceCore"
                ),
                iam.ManagedPolicy.from_aws_managed_policy_name(
                    "AmazonS3ReadOnlyAccess"
                ),
            ],
        )

        # UserData: install DB clients and Python tooling
        user_data = ec2.UserData.for_linux()
        user_data.add_commands(
            "#!/bin/bash",
            "yum update -y",
            "yum install -y postgresql16 mysql python3-pip",
            "pip3 install pyarrow boto3",
        )

        # Amazon Linux 2023 AMI
        machine_image = ec2.MachineImage.latest_amazon_linux2023()

        # EC2 instance in a private subnet (SSM works via NAT gateway)
        self.instance = ec2.Instance(
            self,
            "BastionInstance",
            instance_type=ec2.InstanceType.of(
                ec2.InstanceClass.BURSTABLE3,
                ec2.InstanceSize.MICRO,
            ),
            machine_image=machine_image,
            vpc=vpc,
            vpc_subnets=ec2.SubnetSelection(
                subnet_type=ec2.SubnetType.PRIVATE_WITH_EGRESS,
            ),
            security_group=bastion_sg,
            role=role,
            user_data=user_data,
        )

        # Tag the instance
        from aws_cdk import Tags

        Tags.of(self.instance).add("Name", "aws-context-sample-bastion")

        # Output the instance ID (needed for SSM sessions)
        CfnOutput(
            self,
            "BastionInstanceId",
            value=self.instance.instance_id,
            description="Bastion EC2 instance ID (use with SSM Session Manager)",
        )
