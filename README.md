# AWS Context Sample — Multi-Source Enterprise Data

A sample project that generates and deploys three interconnected enterprise data sources on AWS, sharing 1,000 employees with a common `employee_id` key across all systems.

## Overview

| System | Storage | Engine | Data Domain |
|---|---|---|---|
| **Payroll** | RDS PostgreSQL 16 | Relational | Pay periods, gross/net pay, taxes, deductions, garnishments |
| **HR** | RDS MySQL 8.0 | Relational | Turnover, hiring, leave, performance reviews, job history |
| **Workforce** | S3 + Glue (Parquet) | Data Lake | Shifts, time & attendance, overtime, skills, capacity planning |

All three systems reference the same set of employees generated from `seed/shared_employees.json`. This enables realistic cross-system analytics such as reconciling payroll hours against time-attendance records or correlating performance reviews with overtime patterns.

## Architecture

```
                        ┌──────────────────────┐
                        │   shared_employees   │
                        │       (1,000)        │
                        └──────────┬───────────┘
              ┌────────────────────┼────────────────────┐
              │                    │                     │
              v                    v                     v
   ┌──────────────────┐ ┌──────────────────┐ ┌──────────────────────┐
   │  Payroll System  │ │    HR System     │ │  Workforce Mgmt      │
   │  (PostgreSQL)    │ │    (MySQL)       │ │  (S3 + Glue)         │
   │                  │ │                  │ │                       │
   │  - departments   │ │  - departments   │ │  - shifts/            │
   │  - employees     │ │  - employees     │ │  - time_attendance/   │
   │  - pay_periods   │ │  - turnover      │ │  - overtime/          │
   │  - pre_process   │ │  - new_hires     │ │  - skills/            │
   │  - processing    │ │  - leave_req     │ │  - capacity/          │
   │  - post_process  │ │  - leave_bal     │ │                       │
   │  - tax_withhold  │ │  - perf_reviews  │ │  Partitioned Parquet  │
   │  - deductions    │ │  - job_history   │ │  (~250K+ records)     │
   │  - garnishments  │ │                  │ │                       │
   └────────┬─────────┘ └────────┬─────────┘ └───────────┬───────────┘
            │                    │                        │
            v                    v                        v
   ┌──────────────────┐ ┌──────────────────┐ ┌──────────────────────┐
   │   RDS Private    │ │   RDS Private    │ │   S3 Bucket          │
   │   Subnet (VPC)   │ │   Subnet (VPC)   │ │   + Glue Catalog     │
   └──────────────────┘ └──────────────────┘ └──────────────────────┘
```

## Prerequisites

- **Python 3.11+** with pip
- **AWS CDK v2** (`npm install -g aws-cdk`)
- **AWS CLI v2** configured with appropriate credentials
- **Docker** (optional, for local database testing)

## Quick Start

### 1. Generate Data

```bash
cd data_generator
pip install -r requirements.txt
python generate_all.py
```

This creates:
- `seed/shared_employees.json` — 1,000 employee records
- `seed/payroll/data.sql` — PostgreSQL INSERT statements
- `seed/hr/data.sql` — MySQL INSERT statements
- `seed/workforce/` — Partitioned Parquet files

### 2. Deploy Infrastructure

```bash
cd cdk
pip install -r requirements.txt
cdk bootstrap   # first time only
cdk deploy --all
```

This provisions:
- VPC with public/private subnets
- RDS PostgreSQL instance (payroll)
- RDS MySQL instance (HR)
- S3 bucket with Glue catalog tables (workforce)

### 3. Seed Databases

```bash
cd scripts

# Payroll (PostgreSQL)
./seed_payroll.sh <rds-endpoint> 5432 payroll_admin payroll

# HR (MySQL)
./seed_hr.sh <rds-endpoint> 3306 hr_admin hr_system

# Workforce (S3)
./seed_workforce.sh <s3-bucket-name>
```

## Data Model

### Cross-System Key

All systems share `employee_id` (format: `EMP-XXXX`) as the primary join key. This enables queries that span payroll, HR, and workforce data.

### Payroll System (PostgreSQL)

| Table | Description | Approximate Rows |
|---|---|---|
| `departments` | Department reference data | 12 |
| `employees` | Employee payroll profiles | 1,000 |
| `pay_periods` | Biweekly pay period definitions | 24 |
| `pre_processing` | Gross pay calculations | ~24,000 |
| `processing` | Net pay after deductions/taxes | ~24,000 |
| `post_processing` | Payment confirmation audit trail | ~24,000 |
| `tax_withholdings` | Federal, state, local tax records | ~96,000 |
| `deductions` | Benefits, 401k, insurance deductions | ~72,000 |
| `garnishments` | Court-ordered withholdings | ~500 |

### HR System (MySQL)

| Table | Description | Approximate Rows |
|---|---|---|
| `departments` | Department reference data | 12 |
| `employees` | Full employee profiles with demographics | 1,000 |
| `turnover_records` | Termination details and exit data | ~120 |
| `new_hires` | Hiring source, offer, and onboarding | ~200 |
| `leave_requests` | PTO, sick, parental leave requests | ~5,000 |
| `leave_balances` | Annual leave accrual and usage | ~4,000 |
| `performance_reviews` | Annual review ratings and comments | ~2,000 |
| `job_history` | Promotions, transfers, salary changes | ~3,000 |

### Workforce Management (S3 + Glue)

| Table | Partitioning | Description | Approximate Rows |
|---|---|---|---|
| `shifts` | year/month | Daily shift schedules | ~212,000 |
| `time_attendance` | year/month | Clock-in/out records | ~212,000 |
| `overtime` | year/month | Overtime approvals | ~5,000 |
| `skills_certifications` | none | Skills and certifications | ~4,000 |
| `capacity_planning` | year/quarter | Department headcount planning | 96 |

## Example Cross-System Queries

### Payroll vs. Time Attendance Reconciliation

```sql
-- Compare paid hours (payroll) with actual hours (workforce)
-- Run via Athena for the workforce side, join with payroll via Glue connection
SELECT
    p.employee_id,
    p.regular_hours AS paid_hours,
    t.actual_hours AS worked_hours,
    (p.regular_hours - t.actual_hours) AS variance
FROM payroll.pre_processing p
JOIN workforce_mgmt.time_attendance t
    ON p.employee_id = t.employee_id
WHERE t.year = '2026' AND t.month = '01';
```

### Skills Gap Analysis with Performance

```sql
-- Find high performers lacking certifications
SELECT
    e.employee_id,
    e.first_name,
    e.last_name,
    pr.overall_rating,
    COUNT(sc.certification_name) AS cert_count
FROM hr_system.employees e
JOIN hr_system.performance_reviews pr ON e.employee_id = pr.employee_id
LEFT JOIN workforce_mgmt.skills_certifications sc
    ON e.employee_id = sc.employee_id
    AND sc.certification_name IS NOT NULL
WHERE pr.overall_rating IN ('4', '5')
GROUP BY e.employee_id, e.first_name, e.last_name, pr.overall_rating
HAVING cert_count = 0;
```

### Overtime Cost by Department

```sql
-- Calculate overtime cost using payroll salary data
SELECT
    o.department,
    COUNT(*) AS overtime_events,
    SUM(o.overtime_hours) AS total_ot_hours,
    SUM(o.overtime_hours * (pe.salary / 2080) * 1.5) AS estimated_ot_cost
FROM workforce_mgmt.overtime o
JOIN payroll.employees pe ON o.employee_id = pe.employee_id
WHERE o.year = '2026'
GROUP BY o.department
ORDER BY estimated_ot_cost DESC;
```

## Project Structure

```
aws-context-sample/
├── README.md
├── cdk/                    # AWS CDK infrastructure
│   ├── app.py
│   ├── cdk.json
│   ├── requirements.txt
│   └── stacks/
│       ├── vpc_stack.py
│       ├── payroll_stack.py
│       ├── hr_stack.py
│       └── workforce_stack.py
├── data_generator/         # Synthetic data generators
│   ├── config.py
│   ├── requirements.txt
│   ├── generate_all.py
│   └── workforce_generator.py
├── scripts/                # Database seeding scripts
│   ├── seed_payroll.sh
│   ├── seed_hr.sh
│   └── seed_workforce.sh
├── seed/                   # Generated data (gitignored)
│   ├── shared_employees.json
│   ├── payroll/
│   ├── hr/
│   └── workforce/
└── sql/                    # Database schemas
    ├── payroll_schema.sql
    └── hr_schema.sql
```

## License

This project is provided as a sample for demonstration and testing purposes.
