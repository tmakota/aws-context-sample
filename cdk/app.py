#!/usr/bin/env python3
import aws_cdk as cdk

from stacks.vpc_stack import VpcStack
from stacks.payroll_stack import PayrollStack
from stacks.hr_stack import HrStack
from stacks.workforce_stack import WorkforceStack
from stacks.bastion_stack import BastionStack

app = cdk.App()

project_name = app.node.try_get_context("project_name") or "aws-context-sample"
environment = app.node.try_get_context("environment") or "dev"

vpc_stack = VpcStack(app, f"{project_name}-vpc-{environment}")

payroll_stack = PayrollStack(
    app,
    f"{project_name}-payroll-{environment}",
    vpc=vpc_stack.vpc,
    rds_security_group=vpc_stack.rds_security_group,
    glue_connection_role=vpc_stack.glue_connection_role,
)
payroll_stack.add_dependency(vpc_stack)

hr_stack = HrStack(
    app,
    f"{project_name}-hr-{environment}",
    vpc=vpc_stack.vpc,
    rds_security_group=vpc_stack.rds_security_group,
    glue_connection_role=vpc_stack.glue_connection_role,
)
hr_stack.add_dependency(vpc_stack)

workforce_stack = WorkforceStack(
    app,
    f"{project_name}-workforce-{environment}",
)

bastion_stack = BastionStack(
    app,
    f"{project_name}-bastion-{environment}",
    vpc=vpc_stack.vpc,
    rds_security_group=vpc_stack.rds_security_group,
)
bastion_stack.add_dependency(vpc_stack)

app.synth()
