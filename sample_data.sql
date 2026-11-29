-- ============================================================================
-- EMPLOYEE PAYROLL SYSTEM - SAMPLE SEED DATA
-- ============================================================================

-- 1. DEPARTMENTS
INSERT INTO departments (dept_id, dept_name, location) VALUES
(1, 'Engineering', 'Building A, 3rd Floor'),
(2, 'Human Resources', 'Building B, 1st Floor'),
(3, 'Finance', 'Building A, 2nd Floor');

-- 2. POSITIONS (Job Roles with Base Salary and Overtime Rates)
INSERT INTO positions (position_id, title, base_salary, hourly_overtime_rate) VALUES
(1, 'Junior Software Engineer', 45000.00, 250.00),
(2, 'Senior Software Engineer', 75000.00, 400.00),
(3, 'HR Executive', 40000.00, 200.00),
(4, 'Financial Analyst', 55000.00, 300.00);

-- 3. EMPLOYEES
INSERT INTO employees (employee_id, first_name, last_name, email, phone, hire_date, dept_id, position_id, status) VALUES
(1, 'Rahul', 'Sharma', 'rahul.sharma@example.com', '9876543210', '2023-01-15', 1, 2, 'ACTIVE'),
(2, 'Priya', 'Patel', 'priya.patel@example.com', '9876543211', '2023-03-20', 1, 1, 'ACTIVE'),
(3, 'Amit', 'Verma', 'amit.verma@example.com', '9876543212', '2022-11-10', 2, 3, 'ACTIVE'),
(4, 'Sneha', 'Rao', 'sneha.rao@example.com', '9876543213', '2023-05-01', 3, 4, 'ACTIVE'),
(5, 'Vikram', 'Singh', 'vikram.singh@example.com', '9876543214', '2023-08-15', 1, 1, 'ACTIVE'),
(6, 'Ananya', 'Iyer', 'ananya.iyer@example.com', '9876543215', '2024-02-01', 2, 3, 'ACTIVE');

-- 4. SYSTEM USERS (admin / admin123, hr_manager / hr123)
INSERT INTO users (user_id, username, password_hash, role, employee_id, is_active) VALUES
(1, 'admin', 'scrypt:32768:8:1$7u7Xt9IFy1OdksYO$2ba493e0d7d845a5e1f110393c0a347710ac755501949c9ea3691d56cca38c6c915b988e30ecec21c50290736731b4e9e9a86efc8dfed92817bcd9cd764d0fcd', 'ADMIN', 1, 1),
(2, 'hr_manager', 'scrypt:32768:8:1$GwLVXoXaqWKAGMlP$8d71de996bed9902890ce1257a7ad9fbb8faee9a451e659dad45d8bd0bd4b68f4bc35310e0d62b034eed5040c6d97bdb37c24d7216455571528c84b4cfd71861', 'HR', 3, 1);

-- 5. ALLOWANCES MASTER
INSERT INTO allowances (allowance_id, name, description, is_percentage, default_value) VALUES
(1, 'House Rent Allowance (HRA)', 'Allowance for housing rent accommodation', 0, 8000.00),
(2, 'Dearness Allowance (DA)', 'Cost of living adjustment allowance', 0, 5000.00),
(3, 'Medical Allowance', 'Fixed allowance for general health expenditures', 0, 2000.00),
(4, 'Conveyance Allowance', 'Travel reimbursement for daily transit', 0, 1500.00);

-- 6. EMPLOYEE ALLOWANCES MAPPINGS
-- Rahul (Senior SWE): HRA 12000, DA 6000, Medical 2500, Conveyance 2000 (Total: 22,500)
INSERT INTO employee_allowances (employee_id, allowance_id, custom_amount) VALUES
(1, 1, 12000.00),
(1, 2, 6000.00),
(1, 3, 2500.00),
(1, 4, 2000.00),
-- Priya (Junior SWE): HRA 6000, DA 3000, Medical 1500, Conveyance 1200 (Total: 11,700)
(2, 1, 6000.00),
(2, 2, 3000.00),
(2, 3, 1500.00),
(2, 4, 1200.00),
-- Amit (HR Exec): HRA 5000, DA 2500, Medical 1500, Conveyance 1000 (Total: 10,000)
(3, 1, 5000.00),
(3, 2, 2500.00),
(3, 3, 1500.00),
(3, 4, 1000.00),
-- Sneha (Finance Analyst): HRA 8000, DA 4000, Medical 2000, Conveyance 1500 (Total: 15,500)
(4, 1, 8000.00),
(4, 2, 4000.00),
(4, 3, 2000.00),
(4, 4, 1500.00),
-- Vikram (Junior SWE)
(5, 1, 6000.00),
(5, 2, 3000.00),
(5, 3, 1500.00),
(5, 4, 1200.00),
-- Ananya (HR Exec)
(6, 1, 5000.00),
(6, 2, 2500.00),
(6, 3, 1500.00),
(6, 4, 1000.00);

-- 7. DEDUCTIONS MASTER
-- PF is 12% of the basic salary earned that month (statutory employee share).
-- TDS is a percentage of gross pay; HR sets each person's rate from their tax bracket.
INSERT INTO deductions (deduction_id, name, description, is_percentage, percent_of, default_value) VALUES
(1, 'Provident Fund (PF)', 'Employee share of provident fund: 12% of basic salary', 1, 'BASIC', 12.00),
(2, 'Income Tax (TDS)', 'Monthly tax deducted at source, as a percentage of gross pay', 1, 'GROSS', 5.00),
(3, 'Health Insurance Scheme', 'Group health policy premium contribution', 0, 'BASIC', 1200.00),
(4, 'Professional Tax (PT)', 'State government professional employment tax', 0, 'BASIC', 200.00);

-- 8. EMPLOYEE DEDUCTIONS MAPPINGS
-- PF and TDS values are percentages; Health Insurance and PT are rupees.
-- Rahul: PF 12% of basic, TDS 7.5% of gross, Health 1500, PT 200
INSERT INTO employee_deductions (employee_id, deduction_id, custom_amount) VALUES
(1, 1, 12.00),
(1, 2, 7.50),
(1, 3, 1500.00),
(1, 4, 200.00),
-- Priya: PF 12%, TDS 4%, Health 1000, PT 200
(2, 1, 12.00),
(2, 2, 4.00),
(2, 3, 1000.00),
(2, 4, 200.00),
-- Amit: PF 12%, TDS 3.5%, Health 1000, PT 200
(3, 1, 12.00),
(3, 2, 3.50),
(3, 3, 1000.00),
(3, 4, 200.00),
-- Sneha: PF 12%, TDS 5%, Health 1200, PT 200
(4, 1, 12.00),
(4, 2, 5.00),
(4, 3, 1200.00),
(4, 4, 200.00),
-- Vikram: PF 12%, TDS 4%
(5, 1, 12.00),
(5, 2, 4.00),
(5, 3, 1000.00),
(5, 4, 200.00),
-- Ananya: PF 12%, TDS 3.5%
(6, 1, 12.00),
(6, 2, 3.50),
(6, 3, 1000.00),
(6, 4, 200.00);

-- 9. SAMPLE ATTENDANCE RECORDS FOR SEPTEMBER 2026 (Days 1 to 20 sample)
-- Rahul Sharma (Full attendance, 6 hours overtime)
INSERT INTO attendance (employee_id, date, status, overtime_hours, notes) VALUES
(1, '2026-09-01', 'PRESENT', 2.0, 'Client release overtime'),
(1, '2026-09-02', 'PRESENT', 0.0, 'Regular work day'),
(1, '2026-09-03', 'PRESENT', 0.0, 'Regular work day'),
(1, '2026-09-04', 'PRESENT', 2.0, 'Sprint wrap-up'),
(1, '2026-09-05', 'PRESENT', 2.0, 'Weekend support shift'),
(1, '2026-09-08', 'PRESENT', 0.0, 'Regular work day'),
(1, '2026-09-09', 'PRESENT', 0.0, 'Regular work day'),
(1, '2026-09-10', 'PRESENT', 0.0, 'Regular work day');

-- Priya Patel (Has 1 unpaid leave and 1 half-day)
INSERT INTO attendance (employee_id, date, status, overtime_hours, notes) VALUES
(2, '2026-09-01', 'PRESENT', 0.0, 'Regular work day'),
(2, '2026-09-02', 'PRESENT', 0.0, 'Regular work day'),
(2, '2026-09-03', 'HALF_DAY', 0.0, 'Personal work afternoon'),
(2, '2026-09-04', 'UNPAID_LEAVE', 0.0, 'Emergency leave without pay'),
(2, '2026-09-05', 'PRESENT', 0.0, 'Regular work day'),
(2, '2026-09-08', 'PAID_LEAVE', 0.0, 'Approved sick leave'),
(2, '2026-09-09', 'PRESENT', 3.0, 'Bug fixing session'),
(2, '2026-09-10', 'PRESENT', 0.0, 'Regular work day');

-- Amit Verma (Full attendance, no overtime)
INSERT INTO attendance (employee_id, date, status, overtime_hours, notes) VALUES
(3, '2026-09-01', 'PRESENT', 0.0, 'On duty'),
(3, '2026-09-02', 'PRESENT', 0.0, 'On duty'),
(3, '2026-09-03', 'PRESENT', 0.0, 'On duty'),
(3, '2026-09-04', 'PRESENT', 0.0, 'On duty'),
(3, '2026-09-05', 'PRESENT', 0.0, 'On duty');

-- 10. SAMPLE PAID PAYROLL FOR AUGUST 2026
-- Period: 2026-08-01 to 2026-08-31 (already approved and paid on 1 September)
-- Rahul Sharma: Base 75000, Overtime 6 hrs @ 400 * 1.5 = 3600, Allowances 22500, Gross 101100
--   PF 12% of 75000 = 9000, TDS 7.5% of 101100 = 7582.50, Health 1500, PT 200 -> Deductions 18282.50, Net 82817.50
INSERT INTO payroll (
    payroll_id, employee_id, period_start, period_end, working_days,
    days_present, unpaid_leave_days, base_salary, leave_deduction,
    overtime_hours, overtime_pay, total_allowances, gross_pay,
    total_deductions, net_pay, payment_status, processed_at, paid_at
) VALUES (
    1, 1, '2026-08-01', '2026-08-31', 30,
    30, 0, 75000.00, 0.00,
    6.0, 3600.00, 22500.00, 101100.00,
    18282.50, 82817.50, 'PAID', '2026-08-31 18:00:00', '2026-09-01 10:00:00'
);

INSERT INTO payroll_items (payroll_id, item_type, item_name, amount) VALUES
(1, 'ALLOWANCE', 'House Rent Allowance (HRA)', 12000.00),
(1, 'ALLOWANCE', 'Dearness Allowance (DA)', 6000.00),
(1, 'ALLOWANCE', 'Medical Allowance', 2500.00),
(1, 'ALLOWANCE', 'Conveyance Allowance', 2000.00),
(1, 'OVERTIME', 'Overtime Pay (6.0 hrs @ 1.5x)', 3600.00),
(1, 'DEDUCTION', 'Provident Fund (PF) @ 12% of basic', 9000.00),
(1, 'DEDUCTION', 'Income Tax (TDS) @ 7.5% of gross', 7582.50),
(1, 'DEDUCTION', 'Health Insurance Scheme', 1500.00),
(1, 'DEDUCTION', 'Professional Tax (PT)', 200.00);

-- Priya Patel: Base 45000, 1 unpaid day = 1500 less, so basic earned 43500
--   Overtime 3 hrs @ 250 * 1.5 = 1125, Allowances 11700, Gross 56325
--   PF 12% of 43500 = 5220, TDS 4% of 56325 = 2253, Health 1000, PT 200 -> Deductions 8673, Net 47652
INSERT INTO payroll (
    payroll_id, employee_id, period_start, period_end, working_days,
    days_present, unpaid_leave_days, base_salary, leave_deduction,
    overtime_hours, overtime_pay, total_allowances, gross_pay,
    total_deductions, net_pay, payment_status, processed_at, paid_at
) VALUES (
    2, 2, '2026-08-01', '2026-08-31', 30,
    29, 1.0, 45000.00, 1500.00,
    3.0, 1125.00, 11700.00, 56325.00,
    8673.00, 47652.00, 'PAID', '2026-08-31 18:00:00', '2026-09-01 10:00:00'
);

INSERT INTO payroll_items (payroll_id, item_type, item_name, amount) VALUES
(2, 'ALLOWANCE', 'House Rent Allowance (HRA)', 6000.00),
(2, 'ALLOWANCE', 'Dearness Allowance (DA)', 3000.00),
(2, 'ALLOWANCE', 'Medical Allowance', 1500.00),
(2, 'ALLOWANCE', 'Conveyance Allowance', 1200.00),
(2, 'OVERTIME', 'Overtime Pay (3.0 hrs @ 1.5x)', 1125.00),
(2, 'LEAVE_PENALTY', 'Unpaid Leave Deduction (1.0 days)', 1500.00),
(2, 'DEDUCTION', 'Provident Fund (PF) @ 12% of basic', 5220.00),
(2, 'DEDUCTION', 'Income Tax (TDS) @ 4% of gross', 2253.00),
(2, 'DEDUCTION', 'Health Insurance Scheme', 1000.00),
(2, 'DEDUCTION', 'Professional Tax (PT)', 200.00);
