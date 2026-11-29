-- ============================================================================
-- EMPLOYEE PAYROLL SYSTEM - DATABASE SCHEMA (3NF NORMALIZED)
-- MySQL / MariaDB version (XAMPP works). schema.sql has the same tables for SQLite.
-- Differences: AUTO_INCREMENT instead of AUTOINCREMENT, and plain CREATE INDEX.
-- ============================================================================

DROP TABLE IF EXISTS payroll_items;
DROP TABLE IF EXISTS payroll;
DROP TABLE IF EXISTS employee_deductions;
DROP TABLE IF EXISTS deductions;
DROP TABLE IF EXISTS employee_allowances;
DROP TABLE IF EXISTS allowances;
DROP TABLE IF EXISTS attendance;
DROP TABLE IF EXISTS users;
DROP TABLE IF EXISTS employees;
DROP TABLE IF EXISTS positions;
DROP TABLE IF EXISTS departments;

-- 1. DEPARTMENTS TABLE
CREATE TABLE IF NOT EXISTS departments (
    dept_id INT AUTO_INCREMENT PRIMARY KEY,
    dept_name VARCHAR(100) NOT NULL UNIQUE,
    location VARCHAR(100) NOT NULL
);

-- 2. POSITIONS (JOB ROLES) TABLE
CREATE TABLE IF NOT EXISTS positions (
    position_id INT AUTO_INCREMENT PRIMARY KEY,
    title VARCHAR(100) NOT NULL UNIQUE,
    base_salary DECIMAL(10,2) NOT NULL CHECK (base_salary >= 0),
    hourly_overtime_rate DECIMAL(10,2) NOT NULL DEFAULT 0.0 CHECK (hourly_overtime_rate >= 0)
);

-- 3. EMPLOYEES TABLE
CREATE TABLE IF NOT EXISTS employees (
    employee_id INT AUTO_INCREMENT PRIMARY KEY,
    first_name VARCHAR(50) NOT NULL,
    last_name VARCHAR(50) NOT NULL,
    email VARCHAR(100) NOT NULL UNIQUE,
    phone VARCHAR(20),
    hire_date DATE NOT NULL,
    dept_id INTEGER NOT NULL,
    position_id INTEGER NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'ACTIVE' CHECK (status IN ('ACTIVE', 'ON_LEAVE', 'TERMINATED')),
    FOREIGN KEY (dept_id) REFERENCES departments(dept_id) ON DELETE RESTRICT,
    FOREIGN KEY (position_id) REFERENCES positions(position_id) ON DELETE RESTRICT
);

-- 4. SYSTEM USERS (AUTHENTICATION & ROLES)
CREATE TABLE IF NOT EXISTS users (
    user_id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(20) NOT NULL CHECK (role IN ('ADMIN', 'HR')),
    employee_id INTEGER,
    is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (employee_id) REFERENCES employees(employee_id) ON DELETE SET NULL
);

-- 5. ATTENDANCE TABLE
CREATE TABLE IF NOT EXISTS attendance (
    attendance_id INT AUTO_INCREMENT PRIMARY KEY,
    employee_id INTEGER NOT NULL,
    date DATE NOT NULL,
    status VARCHAR(20) NOT NULL CHECK (status IN ('PRESENT', 'ABSENT', 'HALF_DAY', 'PAID_LEAVE', 'UNPAID_LEAVE')),
    overtime_hours DECIMAL(4,2) NOT NULL DEFAULT 0.0 CHECK (overtime_hours >= 0),
    notes VARCHAR(255),
    FOREIGN KEY (employee_id) REFERENCES employees(employee_id) ON DELETE CASCADE,
    UNIQUE (employee_id, date)
);

-- 6. ALLOWANCES MASTER TABLE
CREATE TABLE IF NOT EXISTS allowances (
    allowance_id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL UNIQUE,
    description TEXT,
    -- 0 = fixed rupee amount, 1 = percentage of the basic salary earned that month
    is_percentage INTEGER NOT NULL DEFAULT 0 CHECK (is_percentage IN (0, 1)),
    default_value DECIMAL(10,2) NOT NULL DEFAULT 0.0 CHECK (default_value >= 0),
    CHECK (is_percentage = 0 OR default_value <= 100)
);

-- 7. EMPLOYEE ALLOWANCES MAPPING (MANY-TO-MANY)
-- custom_amount is in rupees for fixed items and a percentage for percentage items
CREATE TABLE IF NOT EXISTS employee_allowances (
    id INT AUTO_INCREMENT PRIMARY KEY,
    employee_id INTEGER NOT NULL,
    allowance_id INTEGER NOT NULL,
    custom_amount DECIMAL(10,2) NOT NULL CHECK (custom_amount >= 0),
    FOREIGN KEY (employee_id) REFERENCES employees(employee_id) ON DELETE CASCADE,
    FOREIGN KEY (allowance_id) REFERENCES allowances(allowance_id) ON DELETE CASCADE,
    UNIQUE (employee_id, allowance_id)
);

-- 8. DEDUCTIONS MASTER TABLE
CREATE TABLE IF NOT EXISTS deductions (
    deduction_id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL UNIQUE,
    description TEXT,
    -- 0 = fixed rupee amount, 1 = percentage (of the base named in percent_of)
    is_percentage INTEGER NOT NULL DEFAULT 0 CHECK (is_percentage IN (0, 1)),
    -- BASIC = basic salary earned that month (used for PF), GROSS = gross pay (used for TDS)
    percent_of VARCHAR(10) NOT NULL DEFAULT 'BASIC' CHECK (percent_of IN ('BASIC', 'GROSS')),
    default_value DECIMAL(10,2) NOT NULL DEFAULT 0.0 CHECK (default_value >= 0),
    CHECK (is_percentage = 0 OR default_value <= 100)
);

-- 9. EMPLOYEE DEDUCTIONS MAPPING (MANY-TO-MANY)
-- custom_amount is in rupees for fixed items and a percentage for percentage items
CREATE TABLE IF NOT EXISTS employee_deductions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    employee_id INTEGER NOT NULL,
    deduction_id INTEGER NOT NULL,
    custom_amount DECIMAL(10,2) NOT NULL CHECK (custom_amount >= 0),
    FOREIGN KEY (employee_id) REFERENCES employees(employee_id) ON DELETE CASCADE,
    FOREIGN KEY (deduction_id) REFERENCES deductions(deduction_id) ON DELETE CASCADE,
    UNIQUE (employee_id, deduction_id)
);

-- 10. PAYROLL PROCESSED PERIOD TABLE
CREATE TABLE IF NOT EXISTS payroll (
    payroll_id INT AUTO_INCREMENT PRIMARY KEY,
    employee_id INTEGER NOT NULL,
    period_start DATE NOT NULL,
    period_end DATE NOT NULL,
    working_days INTEGER NOT NULL DEFAULT 30 CHECK (working_days > 0),
    days_present DECIMAL(4,1) NOT NULL DEFAULT 0 CHECK (days_present >= 0),
    unpaid_leave_days DECIMAL(4,1) NOT NULL DEFAULT 0 CHECK (unpaid_leave_days >= 0),
    base_salary DECIMAL(10,2) NOT NULL CHECK (base_salary >= 0),
    leave_deduction DECIMAL(10,2) NOT NULL DEFAULT 0.0 CHECK (leave_deduction >= 0),
    overtime_hours DECIMAL(5,2) NOT NULL DEFAULT 0.0 CHECK (overtime_hours >= 0),
    overtime_pay DECIMAL(10,2) NOT NULL DEFAULT 0.0 CHECK (overtime_pay >= 0),
    total_allowances DECIMAL(10,2) NOT NULL DEFAULT 0.0 CHECK (total_allowances >= 0),
    gross_pay DECIMAL(10,2) NOT NULL CHECK (gross_pay >= 0),
    total_deductions DECIMAL(10,2) NOT NULL DEFAULT 0.0 CHECK (total_deductions >= 0),
    net_pay DECIMAL(10,2) NOT NULL CHECK (net_pay >= 0),
    -- New payroll is PENDING until an admin approves it; PAID records are locked
    payment_status VARCHAR(20) NOT NULL DEFAULT 'PENDING' CHECK (payment_status IN ('PENDING', 'PAID')),
    processed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    paid_at TIMESTAMP NULL,
    FOREIGN KEY (employee_id) REFERENCES employees(employee_id) ON DELETE CASCADE,
    UNIQUE (employee_id, period_start, period_end)
);

-- 11. PAYROLL ITEMIZED DETAILS TABLE (FOR TRANSPARENT PAYSLIP BREAKDOWN)
CREATE TABLE IF NOT EXISTS payroll_items (
    item_id INT AUTO_INCREMENT PRIMARY KEY,
    payroll_id INTEGER NOT NULL,
    item_type VARCHAR(20) NOT NULL CHECK (item_type IN ('ALLOWANCE', 'DEDUCTION', 'OVERTIME', 'LEAVE_PENALTY')),
    item_name VARCHAR(100) NOT NULL,
    amount DECIMAL(10,2) NOT NULL,
    FOREIGN KEY (payroll_id) REFERENCES payroll(payroll_id) ON DELETE CASCADE
);

-- ============================================================================
-- PERFORMANCE INDEXES (FOR FREQUENTLY SEARCHED / FILTERED FIELDS)
-- ============================================================================
CREATE INDEX idx_employees_dept ON employees(dept_id);
CREATE INDEX idx_attendance_emp_date ON attendance(employee_id, date);
CREATE INDEX idx_payroll_emp_period ON payroll(employee_id, period_start, period_end);
CREATE INDEX idx_payroll_dates ON payroll(period_start, period_end);
