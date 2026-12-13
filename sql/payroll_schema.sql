-- Payroll System Schema (PostgreSQL)
-- Target: RDS PostgreSQL 16
-- Database: payroll

CREATE SCHEMA IF NOT EXISTS payroll;
SET search_path TO payroll;

-- ---------------------------------------------------------------------------
-- Departments
-- ---------------------------------------------------------------------------
CREATE TABLE departments (
    department_id   SERIAL PRIMARY KEY,
    name            VARCHAR(100) NOT NULL UNIQUE,
    division        VARCHAR(100) NOT NULL,
    cost_center     VARCHAR(20)  NOT NULL UNIQUE,
    created_at      TIMESTAMP    NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMP    NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_departments_division ON departments (division);

-- ---------------------------------------------------------------------------
-- Employees (payroll-relevant subset)
-- ---------------------------------------------------------------------------
CREATE TABLE employees (
    employee_id         VARCHAR(20)  PRIMARY KEY,
    first_name          VARCHAR(100) NOT NULL,
    last_name           VARCHAR(100) NOT NULL,
    email               VARCHAR(255) NOT NULL UNIQUE,
    department_id       INT          NOT NULL REFERENCES departments(department_id),
    job_title           VARCHAR(150) NOT NULL,
    job_level           SMALLINT     NOT NULL CHECK (job_level BETWEEN 1 AND 6),
    salary              NUMERIC(12,2) NOT NULL CHECK (salary > 0),
    pay_frequency       VARCHAR(20)  NOT NULL DEFAULT 'biweekly'
                        CHECK (pay_frequency IN ('weekly','biweekly','semimonthly','monthly')),
    tax_filing_status   VARCHAR(30)  NOT NULL DEFAULT 'single'
                        CHECK (tax_filing_status IN ('single','married_filing_jointly',
                            'married_filing_separately','head_of_household')),
    federal_allowances  SMALLINT     NOT NULL DEFAULT 1,
    state_code          CHAR(2)      NOT NULL,
    hire_date           DATE         NOT NULL,
    termination_date    DATE,
    status              VARCHAR(20)  NOT NULL DEFAULT 'active'
                        CHECK (status IN ('active','terminated','on_leave')),
    created_at          TIMESTAMP    NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMP    NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_employees_department ON employees (department_id);
CREATE INDEX idx_employees_status     ON employees (status);
CREATE INDEX idx_employees_name       ON employees (last_name, first_name);

-- ---------------------------------------------------------------------------
-- Pay Periods
-- ---------------------------------------------------------------------------
CREATE TABLE pay_periods (
    pay_period_id   SERIAL PRIMARY KEY,
    period_start    DATE        NOT NULL,
    period_end      DATE        NOT NULL,
    pay_date        DATE        NOT NULL,
    period_type     VARCHAR(20) NOT NULL DEFAULT 'regular'
                    CHECK (period_type IN ('regular','bonus','correction')),
    status          VARCHAR(20) NOT NULL DEFAULT 'draft'
                    CHECK (status IN ('draft','processing','completed','voided')),
    created_at      TIMESTAMP   NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_pay_period UNIQUE (period_start, period_end, period_type)
);

CREATE INDEX idx_pay_periods_dates ON pay_periods (period_start, period_end);

-- ---------------------------------------------------------------------------
-- Pre-Processing (gross pay calculations before deductions)
-- ---------------------------------------------------------------------------
CREATE TABLE pre_processing (
    pre_processing_id   BIGSERIAL PRIMARY KEY,
    pay_period_id       INT          NOT NULL REFERENCES pay_periods(pay_period_id),
    employee_id         VARCHAR(20)  NOT NULL REFERENCES employees(employee_id),
    base_salary         NUMERIC(12,2) NOT NULL,
    regular_hours       NUMERIC(6,2)  NOT NULL DEFAULT 80.00,
    overtime_hours      NUMERIC(6,2)  NOT NULL DEFAULT 0.00,
    overtime_amount     NUMERIC(10,2) NOT NULL DEFAULT 0.00,
    bonus_amount        NUMERIC(10,2) NOT NULL DEFAULT 0.00,
    commission_amount   NUMERIC(10,2) NOT NULL DEFAULT 0.00,
    gross_pay           NUMERIC(12,2) NOT NULL,
    calculated_at       TIMESTAMP     NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_pre_processing UNIQUE (pay_period_id, employee_id)
);

CREATE INDEX idx_pre_processing_employee ON pre_processing (employee_id);
CREATE INDEX idx_pre_processing_period   ON pre_processing (pay_period_id);

-- ---------------------------------------------------------------------------
-- Processing (net pay after all deductions and withholdings)
-- ---------------------------------------------------------------------------
CREATE TABLE processing (
    processing_id       BIGSERIAL PRIMARY KEY,
    pre_processing_id   BIGINT       NOT NULL REFERENCES pre_processing(pre_processing_id),
    pay_period_id       INT          NOT NULL REFERENCES pay_periods(pay_period_id),
    employee_id         VARCHAR(20)  NOT NULL REFERENCES employees(employee_id),
    gross_pay           NUMERIC(12,2) NOT NULL,
    total_deductions    NUMERIC(10,2) NOT NULL DEFAULT 0.00,
    total_taxes         NUMERIC(10,2) NOT NULL DEFAULT 0.00,
    total_garnishments  NUMERIC(10,2) NOT NULL DEFAULT 0.00,
    net_pay             NUMERIC(12,2) NOT NULL,
    payment_method      VARCHAR(30)   NOT NULL DEFAULT 'direct_deposit'
                        CHECK (payment_method IN ('direct_deposit','check','wire')),
    processed_at        TIMESTAMP     NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_processing UNIQUE (pay_period_id, employee_id)
);

CREATE INDEX idx_processing_employee ON processing (employee_id);
CREATE INDEX idx_processing_period   ON processing (pay_period_id);

-- ---------------------------------------------------------------------------
-- Post-Processing (audit trail and payment confirmations)
-- ---------------------------------------------------------------------------
CREATE TABLE post_processing (
    post_processing_id  BIGSERIAL PRIMARY KEY,
    processing_id       BIGINT       NOT NULL REFERENCES processing(processing_id),
    pay_period_id       INT          NOT NULL REFERENCES pay_periods(pay_period_id),
    employee_id         VARCHAR(20)  NOT NULL REFERENCES employees(employee_id),
    net_pay             NUMERIC(12,2) NOT NULL,
    payment_status      VARCHAR(30)   NOT NULL DEFAULT 'pending'
                        CHECK (payment_status IN ('pending','submitted','confirmed',
                            'failed','reversed')),
    payment_reference   VARCHAR(100),
    submitted_at        TIMESTAMP,
    confirmed_at        TIMESTAMP,
    created_at          TIMESTAMP     NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_post_processing UNIQUE (processing_id)
);

CREATE INDEX idx_post_processing_employee ON post_processing (employee_id);
CREATE INDEX idx_post_processing_status   ON post_processing (payment_status);

-- ---------------------------------------------------------------------------
-- Tax Withholdings
-- ---------------------------------------------------------------------------
CREATE TABLE tax_withholdings (
    withholding_id      BIGSERIAL PRIMARY KEY,
    processing_id       BIGINT       NOT NULL REFERENCES processing(processing_id),
    employee_id         VARCHAR(20)  NOT NULL REFERENCES employees(employee_id),
    tax_type            VARCHAR(50)  NOT NULL
                        CHECK (tax_type IN ('federal_income','state_income','social_security',
                            'medicare','local','additional_medicare')),
    taxable_amount      NUMERIC(12,2) NOT NULL,
    withholding_amount  NUMERIC(10,2) NOT NULL,
    tax_rate            NUMERIC(6,4)  NOT NULL,
    ytd_withholding     NUMERIC(12,2) NOT NULL DEFAULT 0.00,
    created_at          TIMESTAMP     NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_tax_withholdings_processing ON tax_withholdings (processing_id);
CREATE INDEX idx_tax_withholdings_employee   ON tax_withholdings (employee_id);
CREATE INDEX idx_tax_withholdings_type       ON tax_withholdings (tax_type);

-- ---------------------------------------------------------------------------
-- Deductions
-- ---------------------------------------------------------------------------
CREATE TABLE deductions (
    deduction_id        BIGSERIAL PRIMARY KEY,
    processing_id       BIGINT       NOT NULL REFERENCES processing(processing_id),
    employee_id         VARCHAR(20)  NOT NULL REFERENCES employees(employee_id),
    deduction_type      VARCHAR(50)  NOT NULL
                        CHECK (deduction_type IN ('health_insurance','dental_insurance',
                            'vision_insurance','401k','hsa','fsa','life_insurance',
                            'disability_insurance','parking','transit','other')),
    deduction_amount    NUMERIC(10,2) NOT NULL CHECK (deduction_amount >= 0),
    is_pretax           BOOLEAN       NOT NULL DEFAULT TRUE,
    ytd_deduction       NUMERIC(12,2) NOT NULL DEFAULT 0.00,
    created_at          TIMESTAMP     NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_deductions_processing ON deductions (processing_id);
CREATE INDEX idx_deductions_employee   ON deductions (employee_id);
CREATE INDEX idx_deductions_type       ON deductions (deduction_type);

-- ---------------------------------------------------------------------------
-- Garnishments
-- ---------------------------------------------------------------------------
CREATE TABLE garnishments (
    garnishment_id      BIGSERIAL PRIMARY KEY,
    processing_id       BIGINT       NOT NULL REFERENCES processing(processing_id),
    employee_id         VARCHAR(20)  NOT NULL REFERENCES employees(employee_id),
    garnishment_type    VARCHAR(50)  NOT NULL
                        CHECK (garnishment_type IN ('child_support','tax_levy','student_loan',
                            'creditor_garnishment','bankruptcy','other')),
    case_number         VARCHAR(100),
    garnishment_amount  NUMERIC(10,2) NOT NULL CHECK (garnishment_amount >= 0),
    max_percentage      NUMERIC(5,2)  NOT NULL DEFAULT 25.00,
    ytd_garnishment     NUMERIC(12,2) NOT NULL DEFAULT 0.00,
    start_date          DATE          NOT NULL,
    end_date            DATE,
    is_active           BOOLEAN       NOT NULL DEFAULT TRUE,
    created_at          TIMESTAMP     NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_garnishments_processing ON garnishments (processing_id);
CREATE INDEX idx_garnishments_employee   ON garnishments (employee_id);
CREATE INDEX idx_garnishments_active     ON garnishments (is_active) WHERE is_active = TRUE;
