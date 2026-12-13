-- HR System Schema (MySQL)
-- Target: RDS MySQL 8.0
-- Database: hr_system

CREATE DATABASE IF NOT EXISTS hr_system;
USE hr_system;

-- ---------------------------------------------------------------------------
-- Departments
-- ---------------------------------------------------------------------------
CREATE TABLE departments (
    department_id   INT AUTO_INCREMENT PRIMARY KEY,
    name            VARCHAR(100) NOT NULL,
    division        VARCHAR(100) NOT NULL,
    cost_center     VARCHAR(20)  NOT NULL,
    manager_id      VARCHAR(20),
    created_at      TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at      TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uq_dept_name (name),
    UNIQUE KEY uq_dept_cost_center (cost_center),
    INDEX idx_dept_division (division)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ---------------------------------------------------------------------------
-- Employees
-- ---------------------------------------------------------------------------
CREATE TABLE employees (
    employee_id     VARCHAR(20)  NOT NULL PRIMARY KEY,
    first_name      VARCHAR(100) NOT NULL,
    last_name       VARCHAR(100) NOT NULL,
    email           VARCHAR(255) NOT NULL,
    department_id   INT          NOT NULL,
    job_title       VARCHAR(150) NOT NULL,
    job_level       TINYINT      NOT NULL,
    location        VARCHAR(100) NOT NULL,
    hire_date       DATE         NOT NULL,
    termination_date DATE        DEFAULT NULL,
    status          ENUM('active','terminated','on_leave') NOT NULL DEFAULT 'active',
    manager_id      VARCHAR(20)  DEFAULT NULL,
    date_of_birth   DATE,
    gender          ENUM('male','female','non_binary','prefer_not_to_say') DEFAULT NULL,
    ethnicity       VARCHAR(100) DEFAULT NULL,
    created_at      TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at      TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uq_emp_email (email),
    INDEX idx_emp_department (department_id),
    INDEX idx_emp_status (status),
    INDEX idx_emp_name (last_name, first_name),
    INDEX idx_emp_manager (manager_id),
    CONSTRAINT fk_emp_department FOREIGN KEY (department_id) REFERENCES departments(department_id),
    CONSTRAINT fk_emp_manager FOREIGN KEY (manager_id) REFERENCES employees(employee_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Add FK back to departments for manager_id
ALTER TABLE departments
    ADD CONSTRAINT fk_dept_manager FOREIGN KEY (manager_id) REFERENCES employees(employee_id);

-- ---------------------------------------------------------------------------
-- Turnover Records
-- ---------------------------------------------------------------------------
CREATE TABLE turnover_records (
    turnover_id         INT AUTO_INCREMENT PRIMARY KEY,
    employee_id         VARCHAR(20)  NOT NULL,
    department_id       INT          NOT NULL,
    termination_date    DATE         NOT NULL,
    termination_type    ENUM('voluntary','involuntary','retirement','layoff') NOT NULL,
    termination_reason  VARCHAR(255) DEFAULT NULL,
    exit_interview      BOOLEAN      NOT NULL DEFAULT FALSE,
    rehire_eligible     BOOLEAN      NOT NULL DEFAULT TRUE,
    severance_weeks     TINYINT      DEFAULT NULL,
    created_at          TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_turnover_employee (employee_id),
    INDEX idx_turnover_department (department_id),
    INDEX idx_turnover_date (termination_date),
    INDEX idx_turnover_type (termination_type),
    CONSTRAINT fk_turnover_employee FOREIGN KEY (employee_id) REFERENCES employees(employee_id),
    CONSTRAINT fk_turnover_department FOREIGN KEY (department_id) REFERENCES departments(department_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ---------------------------------------------------------------------------
-- New Hires
-- ---------------------------------------------------------------------------
CREATE TABLE new_hires (
    new_hire_id         INT AUTO_INCREMENT PRIMARY KEY,
    employee_id         VARCHAR(20)  NOT NULL,
    department_id       INT          NOT NULL,
    hire_date           DATE         NOT NULL,
    source              ENUM('referral','job_board','recruiter','internal','campus','other') NOT NULL,
    offer_date          DATE         NOT NULL,
    offer_accepted_date DATE         NOT NULL,
    start_date          DATE         NOT NULL,
    starting_salary     DECIMAL(12,2) NOT NULL,
    signing_bonus       DECIMAL(10,2) DEFAULT 0.00,
    relocation_package  BOOLEAN      NOT NULL DEFAULT FALSE,
    onboarding_status   ENUM('pending','in_progress','completed') NOT NULL DEFAULT 'pending',
    created_at          TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_newhire_employee (employee_id),
    INDEX idx_newhire_department (department_id),
    INDEX idx_newhire_date (hire_date),
    INDEX idx_newhire_source (source),
    CONSTRAINT fk_newhire_employee FOREIGN KEY (employee_id) REFERENCES employees(employee_id),
    CONSTRAINT fk_newhire_department FOREIGN KEY (department_id) REFERENCES departments(department_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ---------------------------------------------------------------------------
-- Leave Requests
-- ---------------------------------------------------------------------------
CREATE TABLE leave_requests (
    leave_request_id    INT AUTO_INCREMENT PRIMARY KEY,
    employee_id         VARCHAR(20)  NOT NULL,
    leave_type          ENUM('vacation','sick','personal','parental','bereavement',
                             'jury_duty','military','unpaid') NOT NULL,
    start_date          DATE         NOT NULL,
    end_date            DATE         NOT NULL,
    total_days          DECIMAL(4,1) NOT NULL,
    status              ENUM('pending','approved','denied','cancelled') NOT NULL DEFAULT 'pending',
    approved_by         VARCHAR(20)  DEFAULT NULL,
    reason              TEXT         DEFAULT NULL,
    created_at          TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at          TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_leave_employee (employee_id),
    INDEX idx_leave_dates (start_date, end_date),
    INDEX idx_leave_status (status),
    INDEX idx_leave_type (leave_type),
    CONSTRAINT fk_leave_employee FOREIGN KEY (employee_id) REFERENCES employees(employee_id),
    CONSTRAINT fk_leave_approver FOREIGN KEY (approved_by) REFERENCES employees(employee_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ---------------------------------------------------------------------------
-- Leave Balances
-- ---------------------------------------------------------------------------
CREATE TABLE leave_balances (
    balance_id          INT AUTO_INCREMENT PRIMARY KEY,
    employee_id         VARCHAR(20)  NOT NULL,
    leave_type          ENUM('vacation','sick','personal','parental') NOT NULL,
    year                SMALLINT     NOT NULL,
    total_days          DECIMAL(5,1) NOT NULL DEFAULT 0.0,
    used_days           DECIMAL(5,1) NOT NULL DEFAULT 0.0,
    carried_over        DECIMAL(5,1) NOT NULL DEFAULT 0.0,
    remaining_days      DECIMAL(5,1) GENERATED ALWAYS AS (total_days + carried_over - used_days) STORED,
    created_at          TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at          TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uq_leave_balance (employee_id, leave_type, year),
    INDEX idx_balance_employee (employee_id),
    INDEX idx_balance_year (year),
    CONSTRAINT fk_balance_employee FOREIGN KEY (employee_id) REFERENCES employees(employee_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ---------------------------------------------------------------------------
-- Performance Reviews
-- ---------------------------------------------------------------------------
CREATE TABLE performance_reviews (
    review_id           INT AUTO_INCREMENT PRIMARY KEY,
    employee_id         VARCHAR(20)  NOT NULL,
    reviewer_id         VARCHAR(20)  NOT NULL,
    review_period_start DATE         NOT NULL,
    review_period_end   DATE         NOT NULL,
    overall_rating      ENUM('1','2','3','4','5') NOT NULL
                        COMMENT '1=Needs Improvement, 5=Exceptional',
    goals_rating        ENUM('1','2','3','4','5') NOT NULL,
    competency_rating   ENUM('1','2','3','4','5') NOT NULL,
    self_assessment      TEXT         DEFAULT NULL,
    manager_comments    TEXT         DEFAULT NULL,
    development_plan    TEXT         DEFAULT NULL,
    status              ENUM('draft','submitted','acknowledged','final') NOT NULL DEFAULT 'draft',
    submitted_at        TIMESTAMP    DEFAULT NULL,
    acknowledged_at     TIMESTAMP    DEFAULT NULL,
    created_at          TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at          TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_review_employee (employee_id),
    INDEX idx_review_reviewer (reviewer_id),
    INDEX idx_review_period (review_period_start, review_period_end),
    INDEX idx_review_rating (overall_rating),
    CONSTRAINT fk_review_employee FOREIGN KEY (employee_id) REFERENCES employees(employee_id),
    CONSTRAINT fk_review_reviewer FOREIGN KEY (reviewer_id) REFERENCES employees(employee_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ---------------------------------------------------------------------------
-- Job History
-- ---------------------------------------------------------------------------
CREATE TABLE job_history (
    history_id          INT AUTO_INCREMENT PRIMARY KEY,
    employee_id         VARCHAR(20)  NOT NULL,
    effective_date      DATE         NOT NULL,
    change_type         ENUM('hire','promotion','transfer','title_change',
                             'salary_adjustment','demotion','termination') NOT NULL,
    previous_department_id INT       DEFAULT NULL,
    new_department_id      INT       DEFAULT NULL,
    previous_job_title  VARCHAR(150) DEFAULT NULL,
    new_job_title       VARCHAR(150) DEFAULT NULL,
    previous_job_level  TINYINT      DEFAULT NULL,
    new_job_level       TINYINT      DEFAULT NULL,
    previous_salary     DECIMAL(12,2) DEFAULT NULL,
    new_salary          DECIMAL(12,2) DEFAULT NULL,
    reason              VARCHAR(255) DEFAULT NULL,
    approved_by         VARCHAR(20)  DEFAULT NULL,
    created_at          TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_history_employee (employee_id),
    INDEX idx_history_date (effective_date),
    INDEX idx_history_type (change_type),
    CONSTRAINT fk_history_employee FOREIGN KEY (employee_id) REFERENCES employees(employee_id),
    CONSTRAINT fk_history_prev_dept FOREIGN KEY (previous_department_id) REFERENCES departments(department_id),
    CONSTRAINT fk_history_new_dept FOREIGN KEY (new_department_id) REFERENCES departments(department_id),
    CONSTRAINT fk_history_approver FOREIGN KEY (approved_by) REFERENCES employees(employee_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
