-- HR System Schema (PostgreSQL — Aurora PostgreSQL)
-- Database: hr_system

CREATE TABLE departments (
    department_id     INT PRIMARY KEY,
    name              VARCHAR(100) NOT NULL,
    division          VARCHAR(100) NOT NULL,
    cost_center       VARCHAR(20)  NOT NULL,
    head_count_target INT          DEFAULT 0,
    manager_employee_id VARCHAR(20) DEFAULT NULL
);

CREATE TABLE employees (
    employee_id         VARCHAR(20)   NOT NULL PRIMARY KEY,
    first_name          VARCHAR(100)  NOT NULL,
    last_name           VARCHAR(100)  NOT NULL,
    email               VARCHAR(255)  NOT NULL,
    phone               VARCHAR(50)   DEFAULT NULL,
    date_of_birth       DATE          DEFAULT NULL,
    hire_date           DATE          NOT NULL,
    termination_date    DATE          DEFAULT NULL,
    department_id       INT           NOT NULL REFERENCES departments(department_id),
    job_title           VARCHAR(150)  NOT NULL,
    job_level           SMALLINT      NOT NULL,
    manager_employee_id VARCHAR(20)   DEFAULT NULL,
    salary              NUMERIC(12,2) DEFAULT NULL,
    employment_status   VARCHAR(20)   NOT NULL DEFAULT 'active',
    location            VARCHAR(100)  DEFAULT NULL
);

CREATE INDEX idx_emp_dept ON employees(department_id);
CREATE INDEX idx_emp_status ON employees(employment_status);
CREATE INDEX idx_emp_manager ON employees(manager_employee_id);

CREATE TABLE turnover_records (
    id                  SERIAL PRIMARY KEY,
    employee_id         VARCHAR(20)  NOT NULL REFERENCES employees(employee_id),
    turnover_type       VARCHAR(20)  NOT NULL,
    turnover_reason     VARCHAR(255) DEFAULT NULL,
    termination_date    DATE         NOT NULL,
    tenure_months       INT          DEFAULT NULL,
    rehire_eligible     BOOLEAN      DEFAULT TRUE,
    exit_interview      BOOLEAN      DEFAULT FALSE,
    notes               TEXT         DEFAULT NULL
);

CREATE INDEX idx_turnover_emp ON turnover_records(employee_id);

CREATE TABLE new_hires (
    id                  SERIAL PRIMARY KEY,
    employee_id         VARCHAR(20)  NOT NULL REFERENCES employees(employee_id),
    offer_date          DATE         NOT NULL,
    start_date          DATE         NOT NULL,
    onboarding_status   VARCHAR(30)  DEFAULT 'pending',
    recruiting_source   VARCHAR(50)  DEFAULT NULL,
    hiring_manager_id   VARCHAR(20)  DEFAULT NULL,
    offer_salary        NUMERIC(12,2) DEFAULT NULL,
    background_check    VARCHAR(20)  DEFAULT NULL
);

CREATE INDEX idx_newhire_emp ON new_hires(employee_id);

CREATE TABLE leave_requests (
    id                  SERIAL PRIMARY KEY,
    employee_id         VARCHAR(20)  NOT NULL REFERENCES employees(employee_id),
    leave_type          VARCHAR(30)  NOT NULL,
    start_date          DATE         NOT NULL,
    end_date            DATE         NOT NULL,
    hours_requested     NUMERIC(6,1) DEFAULT NULL,
    status              VARCHAR(20)  NOT NULL DEFAULT 'pending',
    approver_id         VARCHAR(20)  DEFAULT NULL,
    request_date        DATE         DEFAULT NULL,
    notes               TEXT         DEFAULT NULL
);

CREATE INDEX idx_leave_emp ON leave_requests(employee_id);
CREATE INDEX idx_leave_status ON leave_requests(status);
CREATE INDEX idx_leave_type ON leave_requests(leave_type);

CREATE TABLE leave_balances (
    id                  SERIAL PRIMARY KEY,
    employee_id         VARCHAR(20)  NOT NULL REFERENCES employees(employee_id),
    leave_year          SMALLINT     NOT NULL,
    leave_type          VARCHAR(30)  NOT NULL,
    entitled_hours      NUMERIC(6,1) DEFAULT 0,
    used_hours          NUMERIC(6,1) DEFAULT 0,
    remaining_hours     NUMERIC(6,1) DEFAULT 0,
    carry_over_hours    NUMERIC(6,1) DEFAULT 0,
    UNIQUE (employee_id, leave_year, leave_type)
);

CREATE INDEX idx_balance_emp ON leave_balances(employee_id);

CREATE TABLE performance_reviews (
    id                  SERIAL PRIMARY KEY,
    employee_id         VARCHAR(20)  NOT NULL REFERENCES employees(employee_id),
    review_period       VARCHAR(20)  NOT NULL,
    review_type         VARCHAR(20)  DEFAULT 'annual',
    rating              SMALLINT     NOT NULL,
    reviewer_id         VARCHAR(20)  DEFAULT NULL,
    comments            TEXT         DEFAULT NULL,
    goals_met           INT          DEFAULT NULL,
    goals_total         INT          DEFAULT NULL,
    review_date         DATE         NOT NULL
);

CREATE INDEX idx_review_emp ON performance_reviews(employee_id);

CREATE TABLE job_history (
    id                  SERIAL PRIMARY KEY,
    employee_id         VARCHAR(20)  NOT NULL REFERENCES employees(employee_id),
    change_type         VARCHAR(30)  NOT NULL,
    change_date         DATE         NOT NULL,
    old_department_id   INT          DEFAULT NULL,
    new_department_id   INT          DEFAULT NULL,
    old_job_title       VARCHAR(150) DEFAULT NULL,
    new_job_title       VARCHAR(150) DEFAULT NULL,
    old_job_level       SMALLINT     DEFAULT NULL,
    new_job_level       SMALLINT     DEFAULT NULL,
    old_salary          NUMERIC(12,2) DEFAULT NULL,
    new_salary          NUMERIC(12,2) DEFAULT NULL,
    approved_by         VARCHAR(20)  DEFAULT NULL,
    notes               TEXT         DEFAULT NULL
);

CREATE INDEX idx_history_emp ON job_history(employee_id);
CREATE INDEX idx_history_date ON job_history(change_date);
