from aws_cdk import (
    Aws,
    Stack,
    RemovalPolicy,
    aws_s3 as s3,
    aws_glue as glue,
)
from constructs import Construct


class WorkforceStack(Stack):
    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        bucket_name = f"aws-context-sample-workforce-{Aws.ACCOUNT_ID}"

        self.bucket = s3.Bucket(
            self,
            "WorkforceBucket",
            bucket_name=bucket_name,
            auto_delete_objects=True,
            removal_policy=RemovalPolicy.DESTROY,
        )

        self.glue_database = glue.CfnDatabase(
            self,
            "WorkforceDatabase",
            catalog_id=Aws.ACCOUNT_ID,
            database_input=glue.CfnDatabase.DatabaseInputProperty(
                name="workforce_mgmt",
                description="Workforce management data lake",
            ),
        )

        parquet_input_format = "org.apache.hadoop.hive.ql.io.parquet.MapredParquetInputFormat"
        parquet_output_format = "org.apache.hadoop.hive.ql.io.parquet.MapredParquetOutputFormat"
        parquet_serde = "org.apache.hadoop.hive.ql.io.parquet.serde.ParquetHiveSerDe"
        bucket_uri = f"s3://{bucket_name}"

        # --- shifts table ---
        glue.CfnTable(
            self,
            "ShiftsTable",
            catalog_id=Aws.ACCOUNT_ID,
            database_name="workforce_mgmt",
            table_input=glue.CfnTable.TableInputProperty(
                name="shifts",
                description="Employee shift schedules",
                table_type="EXTERNAL_TABLE",
                parameters={"classification": "parquet"},
                partition_keys=[
                    glue.CfnTable.ColumnProperty(name="year", type="string"),
                    glue.CfnTable.ColumnProperty(name="month", type="string"),
                ],
                storage_descriptor=glue.CfnTable.StorageDescriptorProperty(
                    columns=[
                        glue.CfnTable.ColumnProperty(name="employee_id", type="string"),
                        glue.CfnTable.ColumnProperty(name="shift_date", type="string"),
                        glue.CfnTable.ColumnProperty(name="shift_type", type="string"),
                        glue.CfnTable.ColumnProperty(name="scheduled_start", type="string"),
                        glue.CfnTable.ColumnProperty(name="scheduled_end", type="string"),
                        glue.CfnTable.ColumnProperty(name="department", type="string"),
                        glue.CfnTable.ColumnProperty(name="location", type="string"),
                    ],
                    location=f"{bucket_uri}/workforce/shifts/",
                    input_format=parquet_input_format,
                    output_format=parquet_output_format,
                    serde_info=glue.CfnTable.SerdeInfoProperty(
                        serialization_library=parquet_serde,
                    ),
                ),
            ),
        ).add_dependency(self.glue_database)

        # --- time_attendance table ---
        glue.CfnTable(
            self,
            "TimeAttendanceTable",
            catalog_id=Aws.ACCOUNT_ID,
            database_name="workforce_mgmt",
            table_input=glue.CfnTable.TableInputProperty(
                name="time_attendance",
                description="Employee time and attendance records",
                table_type="EXTERNAL_TABLE",
                parameters={"classification": "parquet"},
                partition_keys=[
                    glue.CfnTable.ColumnProperty(name="year", type="string"),
                    glue.CfnTable.ColumnProperty(name="month", type="string"),
                ],
                storage_descriptor=glue.CfnTable.StorageDescriptorProperty(
                    columns=[
                        glue.CfnTable.ColumnProperty(name="employee_id", type="string"),
                        glue.CfnTable.ColumnProperty(name="work_date", type="string"),
                        glue.CfnTable.ColumnProperty(name="clock_in", type="string"),
                        glue.CfnTable.ColumnProperty(name="clock_out", type="string"),
                        glue.CfnTable.ColumnProperty(name="actual_hours", type="double"),
                        glue.CfnTable.ColumnProperty(name="break_minutes", type="int"),
                        glue.CfnTable.ColumnProperty(name="status", type="string"),
                    ],
                    location=f"{bucket_uri}/workforce/time_attendance/",
                    input_format=parquet_input_format,
                    output_format=parquet_output_format,
                    serde_info=glue.CfnTable.SerdeInfoProperty(
                        serialization_library=parquet_serde,
                    ),
                ),
            ),
        ).add_dependency(self.glue_database)

        # --- overtime table ---
        glue.CfnTable(
            self,
            "OvertimeTable",
            catalog_id=Aws.ACCOUNT_ID,
            database_name="workforce_mgmt",
            table_input=glue.CfnTable.TableInputProperty(
                name="overtime",
                description="Employee overtime records",
                table_type="EXTERNAL_TABLE",
                parameters={"classification": "parquet"},
                partition_keys=[
                    glue.CfnTable.ColumnProperty(name="year", type="string"),
                    glue.CfnTable.ColumnProperty(name="month", type="string"),
                ],
                storage_descriptor=glue.CfnTable.StorageDescriptorProperty(
                    columns=[
                        glue.CfnTable.ColumnProperty(name="employee_id", type="string"),
                        glue.CfnTable.ColumnProperty(name="work_date", type="string"),
                        glue.CfnTable.ColumnProperty(name="regular_hours", type="double"),
                        glue.CfnTable.ColumnProperty(name="overtime_hours", type="double"),
                        glue.CfnTable.ColumnProperty(name="double_time_hours", type="double"),
                        glue.CfnTable.ColumnProperty(name="reason", type="string"),
                        glue.CfnTable.ColumnProperty(name="approved_by", type="string"),
                    ],
                    location=f"{bucket_uri}/workforce/overtime/",
                    input_format=parquet_input_format,
                    output_format=parquet_output_format,
                    serde_info=glue.CfnTable.SerdeInfoProperty(
                        serialization_library=parquet_serde,
                    ),
                ),
            ),
        ).add_dependency(self.glue_database)

        # --- skills_certifications table ---
        glue.CfnTable(
            self,
            "SkillsCertificationsTable",
            catalog_id=Aws.ACCOUNT_ID,
            database_name="workforce_mgmt",
            table_input=glue.CfnTable.TableInputProperty(
                name="skills_certifications",
                description="Employee skills and certifications",
                table_type="EXTERNAL_TABLE",
                parameters={"classification": "parquet"},
                storage_descriptor=glue.CfnTable.StorageDescriptorProperty(
                    columns=[
                        glue.CfnTable.ColumnProperty(name="employee_id", type="string"),
                        glue.CfnTable.ColumnProperty(name="skill_name", type="string"),
                        glue.CfnTable.ColumnProperty(name="proficiency_level", type="string"),
                        glue.CfnTable.ColumnProperty(name="certification_name", type="string"),
                        glue.CfnTable.ColumnProperty(name="certified_date", type="string"),
                        glue.CfnTable.ColumnProperty(name="expiry_date", type="string"),
                    ],
                    location=f"{bucket_uri}/workforce/skills/",
                    input_format=parquet_input_format,
                    output_format=parquet_output_format,
                    serde_info=glue.CfnTable.SerdeInfoProperty(
                        serialization_library=parquet_serde,
                    ),
                ),
            ),
        ).add_dependency(self.glue_database)

        # --- capacity_planning table ---
        glue.CfnTable(
            self,
            "CapacityPlanningTable",
            catalog_id=Aws.ACCOUNT_ID,
            database_name="workforce_mgmt",
            table_input=glue.CfnTable.TableInputProperty(
                name="capacity_planning",
                description="Department capacity planning data",
                table_type="EXTERNAL_TABLE",
                parameters={"classification": "parquet"},
                partition_keys=[
                    glue.CfnTable.ColumnProperty(name="year", type="string"),
                    glue.CfnTable.ColumnProperty(name="quarter", type="string"),
                ],
                storage_descriptor=glue.CfnTable.StorageDescriptorProperty(
                    columns=[
                        glue.CfnTable.ColumnProperty(name="department", type="string"),
                        glue.CfnTable.ColumnProperty(name="headcount_actual", type="int"),
                        glue.CfnTable.ColumnProperty(name="headcount_target", type="int"),
                        glue.CfnTable.ColumnProperty(name="fte_actual", type="double"),
                        glue.CfnTable.ColumnProperty(name="fte_target", type="double"),
                        glue.CfnTable.ColumnProperty(name="open_positions", type="int"),
                        glue.CfnTable.ColumnProperty(name="attrition_rate", type="double"),
                    ],
                    location=f"{bucket_uri}/workforce/capacity/",
                    input_format=parquet_input_format,
                    output_format=parquet_output_format,
                    serde_info=glue.CfnTable.SerdeInfoProperty(
                        serialization_library=parquet_serde,
                    ),
                ),
            ),
        ).add_dependency(self.glue_database)
