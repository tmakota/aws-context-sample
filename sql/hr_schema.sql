-- HR System Schema (MySQL)
-- Column names match data_generator/hr_generator.py output exactly

CREATE DATABASE IF NOT EXISTS hr_system;
USE hr_system;

CREATE TABLE departments (
    department_id     INT PRIMARY KEY,
    name              VARCHAR(100) NOT NULL,
    division          VARCHAR(100) NOT NULL,
    cost_center       VARCHAR(20)  NOT NULL,
    head_count_target INT          DEFAULT 0,
    manager_employee_id VARCHAR(20) DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE employees (
    employee_id         VARCHAR(20)   NOT NULL PRIMARY KEY,
    first_name          VARCHAR(100)  NOT NULL,
    last_name           VARCHAR(100)  NOT NULL,
    email               VARCHAR(255)  NOT NULL,
    phone               VARCHAR(50)   DEFAULT NULL,
    date_of_birth       DATE          DEFAULT NULL,
    hire_date           DATE          NOT NULL,
    termination_date    DATE          DEFAULT NULL,
    department_id       INT           NOT NULL,
    job_title           VARCHAR(150)  NOT NULL,
    job_level           TINYINT       NOT NULL,
    manager_employee_id VARCHAR(20)   DEFAULT NULL,
    salary              DECIMAL(12,2) DEFAULT NULL,
    employment_status   VARCHAR(20)   NOT NULL DEFAULT 'active',
    location            VARCHAR(100)  DEFAULT NULL,
    INDEX idx_emp_dept (department_id),
    INDEX idx_emp_status (employment_status),
    INDEX idx_emp_manager (manager_employee_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE turnover_records (
    id                  INT AUTO_INCREMENT PRIMARY KEY,
    employee_id         VARCHAR(20)  NOT NULL,
    turnover_type       VARCHAR(20)  NOT NULL,
    turnover_reason     VARCHAR(255) DEFAULT NULL,
    termination_date    DATE         NOT NULL,
    tenure_months       INT          DEFAULT NULL,
    rehire_eligible     BOOLEAN      DEFAULT TRUE,
    exit_interview      BOOLEAN      DEFAULT FALSE,
    notes               TEXT         DEFAULT NULL,
    INDEX idx_turnover_emp (employee_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE new_hires (
    id                  INT AUTO_INCREMENT PRIMARY KEY,
    employee_id         VARCHAR(20)  NOT NULL,
    offer_date          DATE         NOT NULL,
    start_date          DATE         NOT NULL,
    onboarding_status   VARCHAR(30)  DEFAULT 'pending',
    recruiting_source   VARCHAR(50)  DEFAULT NULL,
    hiring_manager_id   VARCHAR(20)  DEFAULT NULL,
    offer_salary        DECIMAL(12,2) DEFAULT NULL,
    background_check    VARCHAR(20)  DEFAULT NULL,
    INDEX idx_newhire_emp (employee_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE leave_requests (
    id                  INT AUTO_INCREMENT PRIMARY KEY,
    employee_id         VARCHAR(20)  NOT NULL,
    leave_type          VARCHAR(30)  NOT NULL,
    start_date          DATE         NOT NULL,
    end_date            DATE         NOT NULL,
    hours_requested     DECIMAL(6,1) DEFAULT NULL,
    status              VARCHAR(20)  NOT NULL DEFAULT 'pending',
    approver_id         VARCHAR(20)  DEFAULT NULL,
    request_date        DATE         DEFAULT NULL,
    notes               TEXT         DEFAULT NULL,
    INDEX idx_leave_emp (employee_id),
    INDEX idx_leave_status (status),
    INDEX idx_leave_type (leave_type)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE leave_balances (
    id                  INT AUTO_INCREMENT PRIMARY KEY,
    employee_id         VARCHAR(20)  NOT NULL,
    leave_year          SMALLINT     NOT NULL,
    leave_type          VARCHAR(30)  NOT NULL,
    entitled_hours      DECIMAL(6,1) DEFAULT 0,
    used_hours          DECIMAL(6,1) DEFAULT 0,
    remaining_hours     DECIMAL(6,1) DEFAULT 0,
    carry_over_hours    DECIMAL(6,1) DEFAULT 0,
    UNIQUE KEY uq_balance (employee_id, leave_year, leave_type),
    INDEX idx_balance_emp (employee_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE performance_reviews (
    id                  INT AUTO_INCREMENT PRIMARY KEY,
    employee_id         VARCHAR(20)  NOT NULL,
    review_period       VARCHAR(20)  NOT NULL,
    review_type         VARCHAR(20)  DEFAULT 'annual',
    rating              TINYINT      NOT NULL,
    reviewer_id         VARCHAR(20)  DEFAULT NULL,
    comments            TEXT         DEFAULT NULL,
    goals_met           INT          DEFAULT NULL,
    goals_total         INT          DEFAULT NULL,
    review_date         DATE         NOT NULL,
    INDEX idx_review_emp (employee_id),
    INDEX idx_review_period (review_period)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE job_history (
    id                  INT AUTO_INCREMENT PRIMARY KEY,
    employee_id         VARCHAR(20)  NOT NULL,
    change_type         VARCHAR(30)  NOT NULL,
    change_date         DATE         NOT NULL,
    old_department_id   INT          DEFAULT NULL,
    new_department_id   INT          DEFAULT NULL,
    old_job_title       VARCHAR(150) DEFAULT NULL,
    new_job_title       VARCHAR(150) DEFAULT NULL,
    old_job_level       TINYINT      DEFAULT NULL,
    new_job_level       TINYINT      DEFAULT NULL,
    old_salary          DECIMAL(12,2) DEFAULT NULL,
    new_salary          DECIMAL(12,2) DEFAULT NULL,
    approved_by         VARCHAR(20)  DEFAULT NULL,
    notes               TEXT         DEFAULT NULL,
    INDEX idx_history_emp (employee_id),
    INDEX idx_history_date (change_date)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
