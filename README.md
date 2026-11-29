# Employee Payroll System (DBMS & Python Mini-Project)

A complete, production-grade, and student-friendly **Employee Payroll System** built for a second-year engineering student. It is designed to demonstrate Database Management System (DBMS) concepts, 3NF normalization, relational constraints, foreign keys, and full-stack software development with Python and Flask.

---

## Quick Start (How to Run)

### 1. Requirements
- Python 3.10+ installed.
- Required packages: `flask`, `reportlab`, `werkzeug` (already in `requirements.txt`).

### 2. Run the Application
You can run the application directly using either:
- **Option A (One-Click on Windows)**: Double-click `run.bat`
- **Option B (Terminal)**:
  ```powershell
  python app.py
  ```

### 3. Open in Browser
- Navigate to: **`http://127.0.0.1:5000`**
- **Default Login Credentials**:
  - **Admin**: Username: `admin` | Password: `admin123` *(Full system access, CRUD, payroll, deletions)*
  - **HR Manager**: Username: `hr_manager` | Password: `hr123` *(Employee view, attendance, payroll calculation)*

---

## 1. Requirements Summary

### Functional Requirements
- **Authentication & Role-Based Access Control**:
  - `ADMIN`: Full CRUD privileges over employees, attendance records, salary structures, payroll execution, and record deletion.
  - `HR`: View employee lists, mark/update daily attendance, compute monthly payroll batches, and view/print payslips.
- **Employee Management**:
  - Add, update, view, and soft-delete/terminate employees.
  - Link employees to departments and job positions with predefined salary bands.
- **Attendance & Overtime Tracking**:
  - Record daily attendance with statuses: `PRESENT`, `HALF_DAY`, `PAID_LEAVE`, `UNPAID_LEAVE`, `ABSENT`.
  - Record daily overtime hours per employee.
- **Customizable Allowances & Deductions**:
  - Master catalog of recurring allowances (HRA, DA, Medical, Conveyance).
  - Master catalog of statutory deductions (PF, Income Tax TDS, Health Insurance, Professional Tax).
  - Ability to customize allowance and deduction amounts per employee.
- **Automated Payroll Computation Engine**:
  - Automatically calculates standard daily rate based on 30 working days.
  - Prorates salary for unpaid leaves and half-days.
  - Computes overtime wages at `1.5×` the position's hourly overtime rate.
  - Aggregates custom allowances into Gross Pay and withholdings into Total Deductions.
  - Stores itemized audit breakdowns for every processed pay period.
- **Payslip Generation & Export**:
  - Formal company header with earnings vs deductions side-by-side grid.
  - Net salary highlighted in figures and ready for 1-click browser printing (`@media print` format) or PDF download.
- **Analytical & Statistical Reports**:
  - Monthly Payroll Register audit trail.
  - Department-wise salary expenditure aggregation.
  - Employee-wise annual compensation summaries.

### Non-Functional Requirements
- **Data Integrity**: Enforced foreign key cascading, unique constraints on emails, usernames, and composite periods.
- **Simplicity & Readability**: Clean MVC/DAO architecture without unnecessary complex ORM magic.
- **Zero-Setup Portability**: Default SQLite database engine allows instant execution on any laptop; full MySQL scripts provided for lab submissions.

---

## 2. Database Design & 3NF Schema

### Schema Tables (3NF Normalized)
1. **`departments`**: `(dept_id PK, dept_name UNIQUE, location)`
2. **`positions`**: `(position_id PK, title UNIQUE, base_salary CHECK(>=0), hourly_overtime_rate CHECK(>=0))`
3. **`employees`**: `(employee_id PK, first_name, last_name, email UNIQUE, phone, hire_date, dept_id FK, position_id FK, status CHECK)`
4. **`users`**: `(user_id PK, username UNIQUE, password_hash, role CHECK('ADMIN','HR'), employee_id FK, is_active)`
5. **`attendance`**: `(attendance_id PK, employee_id FK, date, status CHECK, overtime_hours CHECK(>=0), notes, UNIQUE(employee_id, date))`
6. **`allowances`**: `(allowance_id PK, name UNIQUE, description, is_percentage, default_value CHECK(>=0))`
7. **`employee_allowances`**: `(id PK, employee_id FK, allowance_id FK, custom_amount CHECK(>=0), UNIQUE(employee_id, allowance_id))`
8. **`deductions`**: `(deduction_id PK, name UNIQUE, description, is_percentage, default_value CHECK(>=0))`
9. **`employee_deductions`**: `(id PK, employee_id FK, deduction_id FK, custom_amount CHECK(>=0), UNIQUE(employee_id, deduction_id))`
10. **`payroll`**: `(payroll_id PK, employee_id FK, period_start, period_end, working_days, days_present, unpaid_leave_days, base_salary, leave_deduction, overtime_hours, overtime_pay, total_allowances, gross_pay, total_deductions, net_pay, payment_status, processed_at, UNIQUE(employee_id, period_start, period_end))`
11. **`payroll_items`**: `(item_id PK, payroll_id FK, item_type CHECK, item_name, amount)`

### Indexes for Performance
- `CREATE INDEX idx_employees_dept ON employees(dept_id);`
- `CREATE INDEX idx_attendance_emp_date ON attendance(employee_id, date);`
- `CREATE INDEX idx_payroll_emp_period ON payroll(employee_id, period_start, period_end);`

### Textual ER Diagram Description
- **DEPARTMENTS (1) ──< EMPLOYEES (N)**: One department contains many employees. (`dept_id` FK in `employees`).
- **POSITIONS (1) ──< EMPLOYEES (N)**: One job position/role is assigned to many employees. (`position_id` FK in `employees`).
- **EMPLOYEES (1) ──< ATTENDANCE (N)**: One employee has many daily attendance entries. Composite unique on `(employee_id, date)`.
- **EMPLOYEES (M) ──< EMPLOYEE_ALLOWANCES >── (N) ALLOWANCES**: Many-to-many relationship mapping employees to individual recurring allowances.
- **EMPLOYEES (M) ──< EMPLOYEE_DEDUCTIONS >── (N) DEDUCTIONS**: Many-to-many relationship mapping employees to statutory deductions.
- **EMPLOYEES (1) ──< PAYROLL (N)**: One employee has one payroll record per billing period.
- **PAYROLL (1) ──< PAYROLL_ITEMS (N)**: One processed payroll record has multiple itemized entries for transparent payslip breakdown.

---

## 3. Sample Data
The database is pre-seeded with:
- **3 Departments**: Engineering, Human Resources, Finance.
- **4 Positions**: Junior SWE (Base ₹45,000), Senior SWE (Base ₹75,000), HR Executive (Base ₹40,000), Financial Analyst (Base ₹55,000).
- **6 Employees**: Rahul Sharma, Priya Patel, Amit Verma, Sneha Rao, Vikram Singh, Ananya Iyer.
- **2 System Users**: `admin` (Admin) and `hr_manager` (HR).
- Pre-configured Allowances (HRA, DA, Medical, Conveyance) & Deductions (PF, TDS, Health Insurance, Professional Tax).
- Real-world attendance records showing full days, half-days, unpaid leaves, and overtime shifts.

---

## 4. Core Business Logic & Payroll Formulas

### Formulas
$$\text{Daily Rate} = \frac{\text{Base Salary}}{\text{Standard Working Days (30)}}$$
$$\text{Leave Deduction} = \text{Unpaid Leave Days} \times \text{Daily Rate}$$
$$\text{Earned Base} = \max(0, \text{Base Salary} - \text{Leave Deduction})$$
$$\text{Overtime Pay} = \text{Overtime Hours} \times \text{Hourly Rate} \times 1.5$$
$$\text{Total Allowances} = \sum \text{Assigned Allowances (HRA + DA + Medical + Conveyance)}$$
$$\text{Gross Pay} = \text{Earned Base} + \text{Overtime Pay} + \text{Total Allowances}$$
$$\text{Total Deductions} = \sum \text{Assigned Deductions (PF + TDS + Health Insurance + PT)}$$
$$\text{Net Salary} = \text{Gross Pay} - \text{Total Deductions}$$

### Handling Edge Cases
- **Missing Attendance Days**: Default to unpaid absence if unexcused, deducting the prorated daily rate.
- **Half-Day Attendance**: Registers as `0.5` days worked and `0.5` days leave deduction.
- **Approved Paid Leave**: Registers with `0` salary penalty.
- **Multiple Allowances & Deductions**: Dynamically summed from `employee_allowances` and `employee_deductions` tables.

---

## 5. Project Folder Structure

```
Employee Payroll System/
│
├── config.py                 # Configuration settings (paths, keys, rules, company meta)
├── database.py               # Database connections, query helpers, and initialization
├── schema.sql                # 3NF DDL script (tables, constraints, indexes)
├── sample_data.sql           # Realistic seed data for employees, attendance, payroll
│
├── models/
│   ├── employee.py           # Employee, Department, and Position DAO operations
│   ├── attendance.py         # Daily & monthly attendance aggregation
│   ├── allowance_deduction.py# Allowance & deduction mapping operations
│   └── payroll.py            # Core business calculation engine & report queries
│
├── static/
│   ├── css/
│   │   └── style.css         # Complete UI design system, modern cards, and print layout
│   └── js/
│       └── main.js           # Live table search, dynamic input sums, print triggers
│
├── templates/
│   ├── base.html             # Main layout with navigation sidebar and flash alerts
│   ├── login.html            # Clean sign-in screen
│   ├── dashboard.html        # Analytical overview & KPI metric cards
│   ├── employees/
│   │   ├── list.html         # Searchable directory with filter badges
│   │   └── form.html         # Add/Edit employee modal/form
│   ├── attendance/
│   │   └── index.html        # Daily shift roster logger
│   ├── allowances_deductions/
│   │   └── employee_config.html # Salary structure configuration
│   ├── payroll/
│   │   ├── run.html          # "Run Payroll" batch calculator wizard
│   │   ├── register.html     # Monthly Payroll Register table
│   │   └── payslip.html      # Professional printable employee payslip
│   └── reports/
│       └── index.html        # Department expenditure and yearly summaries
│
├── app.py                    # Flask web application controller and routes
├── test_payroll.py           # Unit tests for payroll business logic
├── test_app_endpoints.py     # End-to-end integration test suite
├── requirements.txt          # Dependencies list
├── run.bat                   # 1-Click Windows execution script
└── README.md                 # Complete documentation & viva handbook
```

---

## 6. Ready-to-Run SQL Queries for Reports

### 1. Monthly Payroll Register
```sql
SELECT p.payroll_id, e.first_name, e.last_name, d.dept_name, pos.title,
       p.base_salary, p.leave_deduction, p.overtime_pay, p.total_allowances,
       p.gross_pay, p.total_deductions, p.net_pay
FROM payroll p
JOIN employees e ON p.employee_id = e.employee_id
JOIN departments d ON e.dept_id = d.dept_id
JOIN positions pos ON e.position_id = pos.position_id
WHERE p.period_start = '2026-09-01' AND p.period_end = '2026-09-30'
ORDER BY p.payroll_id ASC;
```
*Purpose*: Multi-table JOIN combining employee profiles, job tiers, and departments to display individual net payout for an audit period.

### 2. Department-Wise Total Salary Expense
```sql
SELECT d.dept_name,
       COUNT(p.payroll_id) as total_employees,
       SUM(p.gross_pay) as total_gross_expense,
       SUM(p.total_deductions) as total_tax_and_deductions,
       SUM(p.net_pay) as total_net_disbursed
FROM departments d
JOIN employees e ON d.dept_id = e.dept_id
JOIN payroll p ON e.employee_id = p.employee_id
GROUP BY d.dept_id, d.dept_name
ORDER BY total_net_disbursed DESC;
```
*Purpose*: Uses `GROUP BY` and aggregate functions `SUM()` and `COUNT()` to compute departmental labor cost.

### 3. Employee-Wise Yearly Total Earnings
```sql
SELECT e.employee_id, e.first_name, e.last_name, d.dept_name, pos.title,
       COUNT(p.payroll_id) as periods_processed,
       SUM(p.gross_pay) as yearly_gross_pay,
       SUM(p.total_deductions) as yearly_deductions,
       SUM(p.net_pay) as yearly_net_pay
FROM employees e
JOIN departments d ON e.dept_id = d.dept_id
JOIN positions pos ON e.position_id = pos.position_id
JOIN payroll p ON e.employee_id = p.employee_id
WHERE strftime('%Y', p.period_start) = '2026'
GROUP BY e.employee_id, e.first_name, e.last_name, d.dept_name, pos.title
ORDER BY yearly_net_pay DESC;
```
*Purpose*: Computes annual cumulative income, tax withholdings, and take-home pay per employee.

---

## 7. Testing & Lab Demo Script

### Step-by-Step Viva Demo Sequence
1. **Show Login**: Open `http://127.0.0.1:5000/login`. Log in as `admin` (`admin123`).
2. **Explain Dashboard**: Highlight the KPI cards (Active Employees, Departments, Total Disbursed) and recent payroll batches.
3. **Show Employee Management**: Go to `Employees`. Demonstrate instantaneous search (e.g., search for "Rahul"). Open "Pay Config" for an employee to show how HRA/DA and PF/TDS can be configured per person.
4. **Log Attendance**: Navigate to `Attendance`. Show the roster for a selected date. Mark an employee as `HALF_DAY` or `UNPAID_LEAVE` and add 2 hours overtime.
5. **Run Payroll**: Navigate to `Run Payroll`. Select period `2026-09-01` to `2026-09-30`. Click "Compute & Finalize".
6. **Inspect Payroll Register**: Review the computed values: Base Pay, Leave Deductions, Overtime Pay, Gross, and Net.
7. **View & Print Payslip**: Click "Payslip" for Rahul Sharma. Demonstrate the printable view (`Ctrl+P`) with company branding, itemized tables, and net pay in figures.
8. **Show SQL Reports**: Go to `Reports & Audits`. Show the Department-wise expenditure and Annual compensation tables.

### Key Test Cases
| Test ID | Scenario | Input | Expected Output | Status |
|---|---|---|---|---|
| TC-01 | Full Attendance Calculation | Rahul Sharma (Base ₹75k, 6h OT, Allowances ₹22.5k, Deductions ₹15.2k) | Gross: ₹1,01,100, Net: ₹85,900 | PASS |
| TC-02 | Unpaid Leave Proration | Priya Patel (Base ₹45k, 1.5 unpaid days, 3h OT) | Leave Penalty: ₹2,250, Net: ₹48,275 | PASS |
| TC-03 | Overtime Rate Multiplier | 6 hours OT @ ₹400/hr × 1.5 | Overtime Pay = ₹3,600 | PASS |
| TC-04 | Duplicate Period Handling | Running payroll twice for same period | Updates existing record without duplicate key error | PASS |
| TC-05 | RBAC Security Check | HR role attempting to delete an employee | HTTP 403 / Access Denied banner | PASS |

---

## 8. Viva Questions & Model Answers

**Q1: Why is this database considered normalized in 3NF?**  
*Answer*: 
- 1NF: All columns store atomic, single-valued attributes (no comma-separated values).
- 2NF: All non-key attributes are fully functionally dependent on the primary key (no partial dependencies).
- 3NF: No transitive dependencies exist. For example, department locations are stored in `departments`, not duplicated in `employees`.

**Q2: What is the purpose of foreign keys and cascade rules?**  
*Answer*: Foreign keys (`dept_id`, `position_id`, `employee_id`) enforce referential integrity. We use `ON DELETE RESTRICT` for departments so an active department cannot be accidentally dropped while employees belong to it, and `ON DELETE CASCADE` on `payroll_items` so itemized entries are cleaned up automatically if a payroll record is removed.

**Q3: How is payroll calculated mathematically?**  
*Answer*: We compute the daily rate as $\frac{\text{Base Salary}}{30}$. Unpaid days and half-days subtract a prorated amount. Overtime is calculated at $\text{Hours} \times \text{Rate} \times 1.5$. Individual allowances are added to determine Gross Pay, and statutory deductions (PF, TDS, Insurance, PT) are subtracted to calculate the final Net Take-Home Pay.

**Q4: Why separate master allowances and employee allowances?**  
*Answer*: This implements a Normalized Many-to-Many design. The master `allowances` table defines corporate standard items (like HRA or Medical Allowance), while `employee_allowances` stores employee-specific overrides without altering corporate defaults.

**Q5: How would you extend this system in a real-world enterprise?**  
*Answer*: We would integrate direct bank NEFT/ACH payment APIs, biometric fingerprint/RFID attendance hardware, automated email delivery of password-protected PDF payslips, and self-service portals for employees to submit leave requests and tax exemption proofs.

---

## 9. Two-Minute Viva Pitch Script

> *"Good morning, examiners. For my mini-project, I have built an **Employee Payroll System** designed to automate workforce management, shift attendance, and monthly salary disbursement.*
>
> *From a database perspective, the system is designed in **Third Normal Form (3NF)** with 11 relational tables, primary and foreign key constraints, check constraints, and performance indexes.*
>
> *The system features **Role-Based Access Control** for Admin and HR users. HR can log daily attendance—including half-days, unpaid leaves, and overtime hours—as well as configure customized allowance and deduction components per employee.*
>
> *Our automated **Payroll Engine** prorates base pay according to attendance, calculates overtime at 1.5× hourly rate, and generates itemized payroll registers and formal printable payslips.*
>
> *Finally, the system produces **real-time SQL analytical reports**, including department-wise expenditure breakdowns and annual employee compensation registers.*
>
> *The project is built with Python and Flask, supporting both SQLite and MySQL."*
