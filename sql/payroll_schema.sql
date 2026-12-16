-- Payroll System Schema (PostgreSQL — Aurora PostgreSQL)
-- Column names match data_generator/payroll_generator.py output exactly

CREATE SCHEMA IF NOT EXISTS payroll;
SET search_path TO payroll, public;

CREATE TABLE departments (
    department_id     INT PRIMARY KEY,
    name              VARCHAR(100) NOT NULL,
    division          VARCHAR(100),
    cost_center       VARCHAR(20)
);

CREATE TABLE employees (
    employee_id         VARCHAR(20) PRIMARY KEY,
    first_name          VARCHAR(100) NOT NULL,
    last_name           VARCHAR(100) NOT NULL,
    email               VARCHAR(255) NOT NULL,
    ssn                 VARCHAR(11),
    date_of_birth       DATE,
    hire_date           DATE NOT NULL,
    termination_date    DATE,
    department_id       INT NOT NULL REFERENCES departments(department_id),
    job_title           VARCHAR(150) NOT NULL,
    job_level           SMALLINT NOT NULL,
    salary              NUMERIC(12,2) NOT NULL,
    employment_status   VARCHAR(20) NOT NULL DEFAULT 'active',
    pay_grade           VARCHAR(10),
    pay_frequency       VARCHAR(20) DEFAULT 'biweekly',
    bank_account_number VARCHAR(30),
    routing_number      VARCHAR(20),
    payment_method      VARCHAR(30) DEFAULT 'direct_deposit',
    location            VARCHAR(100)
);

CREATE INDEX idx_payroll_emp_dept ON employees(department_id);
CREATE INDEX idx_payroll_emp_status ON employees(employment_status);

CREATE TABLE pay_periods (
    pay_period_id       INT PRIMARY KEY,
    period_start        DATE NOT NULL,
    period_end          DATE NOT NULL,
    pay_date            DATE NOT NULL,
    status              VARCHAR(20) DEFAULT 'completed'
);

CREATE TABLE pre_processing (
    id                  SERIAL PRIMARY KEY,
    employee_id         VARCHAR(20) NOT NULL REFERENCES employees(employee_id),
    pay_period_id       INT NOT NULL REFERENCES pay_periods(pay_period_id),
    regular_hours       NUMERIC(6,2) DEFAULT 0,
    overtime_hours      NUMERIC(6,2) DEFAULT 0,
    pto_hours           NUMERIC(6,2) DEFAULT 0,
    sick_hours          NUMERIC(6,2) DEFAULT 0,
    holiday_hours       NUMERIC(6,2) DEFAULT 0,
    regular_rate        NUMERIC(10,2) DEFAULT 0,
    overtime_rate       NUMERIC(10,2) DEFAULT 0,
    gross_earnings      NUMERIC(12,2) DEFAULT 0
);

CREATE INDEX idx_preproc_emp ON pre_processing(employee_id);
CREATE INDEX idx_preproc_period ON pre_processing(pay_period_id);

CREATE TABLE processing (
    id                  SERIAL PRIMARY KEY,
    employee_id         VARCHAR(20) NOT NULL REFERENCES employees(employee_id),
    pay_period_id       INT NOT NULL REFERENCES pay_periods(pay_period_id),
    gross_pay           NUMERIC(12,2) DEFAULT 0,
    federal_tax         NUMERIC(10,2) DEFAULT 0,
    state_tax           NUMERIC(10,2) DEFAULT 0,
    social_security     NUMERIC(10,2) DEFAULT 0,
    medicare            NUMERIC(10,2) DEFAULT 0,
    total_deductions    NUMERIC(10,2) DEFAULT 0,
    total_garnishments  NUMERIC(10,2) DEFAULT 0,
    net_pay             NUMERIC(12,2) DEFAULT 0
);

CREATE INDEX idx_proc_emp ON processing(employee_id);
CREATE INDEX idx_proc_period ON processing(pay_period_id);

CREATE TABLE post_processing (
    id                  SERIAL PRIMARY KEY,
    employee_id         VARCHAR(20) NOT NULL REFERENCES employees(employee_id),
    pay_period_id       INT NOT NULL REFERENCES pay_periods(pay_period_id),
    payment_method      VARCHAR(30) DEFAULT 'direct_deposit',
    reference_number    VARCHAR(50),
    payment_status      VARCHAR(20) DEFAULT 'completed',
    processed_at        TIMESTAMP DEFAULT NOW()
);

CREATE INDEX idx_postproc_emp ON post_processing(employee_id);

CREATE TABLE tax_withholdings (
    id                  SERIAL PRIMARY KEY,
    employee_id         VARCHAR(20) NOT NULL REFERENCES employees(employee_id),
    filing_status       VARCHAR(30) DEFAULT 'single',
    federal_allowances  SMALLINT DEFAULT 1,
    state_code          VARCHAR(5),
    state_tax_rate      NUMERIC(5,3) DEFAULT 0,
    additional_federal  NUMERIC(10,2) DEFAULT 0,
    additional_state    NUMERIC(10,2) DEFAULT 0,
    effective_date      DATE,
    w4_submitted        BOOLEAN DEFAULT FALSE
);

CREATE INDEX idx_tax_emp ON tax_withholdings(employee_id);

CREATE TABLE deductions (
    id                  SERIAL PRIMARY KEY,
    employee_id         VARCHAR(20) NOT NULL REFERENCES employees(employee_id),
    deduction_code      VARCHAR(30) NOT NULL,
    deduction_name      VARCHAR(100),
    amount_per_period   NUMERIC(10,2) DEFAULT 0,
    is_pretax           BOOLEAN DEFAULT FALSE,
    effective_date      DATE,
    end_date            DATE,
    is_active           BOOLEAN DEFAULT TRUE
);

CREATE INDEX idx_deductions_emp ON deductions(employee_id);

CREATE TABLE garnishments (
    id                  SERIAL PRIMARY KEY,
    employee_id         VARCHAR(20) NOT NULL REFERENCES employees(employee_id),
    garnishment_type    VARCHAR(50),
    amount              NUMERIC(10,2) DEFAULT 0,
    case_number         VARCHAR(50),
    issuing_authority   VARCHAR(200),
    effective_date      DATE,
    end_date            DATE,
    is_active           BOOLEAN DEFAULT TRUE
);

CREATE INDEX idx_garnishments_emp ON garnishments(employee_id);
