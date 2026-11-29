# Employee Payroll System

A payroll web app built with Python, Flask and SQLite, with MySQL as an option. HR records attendance and overtime, the app works out each salary with allowances, PF, TDS and professional tax, an admin approves the payment, and every employee gets a printable payslip.

It is a DBMS mini project, so the database is the core: 11 tables in third normal form with primary and foreign keys, CHECK and UNIQUE constraints, and indexes.

![Payslip for Priya Patel, September 2026](docs/payslip.png)

## Features

- **Sign-in with two roles**, Admin and HR. Passwords are stored as salted hashes, never as plain text.
- **Employees, departments and job positions.** Base salary and overtime rate come from the position.
- **Daily attendance**: present, half day, paid leave, unpaid leave or absent, plus overtime hours.
- **Pay settings per employee**: allowances in rupees, PF as 12% of basic, TDS as a percentage of gross, and fixed health insurance and professional tax.
- **Payroll runs** for any period. Salaries are saved as *Pending*; an admin marks them *Paid*, and paid salaries can no longer change.
- **Payslips** you can print or save as PDF from the browser, a payroll register, and department and yearly reports.

## Run it

**On Windows**, double-click `run.bat`. It installs Flask the first time and starts the app.

**On any system:**

```
pip install -r requirements.txt
python app.py
```

Then open http://127.0.0.1:5000 and sign in:

| Role | Username | Password |
|---|---|---|
| Admin | `admin` | `admin123` |
| HR | `hr_manager` | `hr123` |

The first run creates `payroll.db` with sample data: 3 departments, 4 positions, 6 employees, September attendance and two paid August payslips. Run `python database.py` at any time to reset it to the sample data. A `payroll.db` made by an older version of the app is kept as `payroll-old.db` and replaced with a new one.

Flask's debug mode is off, because it shows source code and a console when something fails. To turn it on while you work on the code, set `FLASK_DEBUG=1` before starting (`set FLASK_DEBUG=1` in Windows cmd).

## How a salary is calculated

1. **Daily rate** = basic salary / 30
2. **Leave deduction** = unpaid days × daily rate (a half day counts as 0.5)
3. **Basic earned** = basic salary − leave deduction
4. **Overtime pay** = overtime hours × hourly rate × 1.5
5. **Gross pay** = basic earned + overtime pay + allowances
6. **Deductions**:
   - PF = 12% of basic earned
   - TDS = the employee's TDS rate × gross pay
   - Health insurance and professional tax are fixed amounts
7. **Net pay** = gross pay − deductions

Worked example: Priya Patel, September 2026 (the payslip above).

| Item | Amount (₹) |
|---|---:|
| Basic salary | 45,000.00 |
| Unpaid leave: 1.5 days × 1,500 | −2,250.00 |
| **Basic earned** | **42,750.00** |
| Allowances: HRA 6,000 + DA 3,000 + medical 1,500 + conveyance 1,200 | 11,700.00 |
| Overtime: 3 hours × 250 × 1.5 | 1,125.00 |
| **Gross pay** | **55,575.00** |
| PF: 12% of 42,750 | −5,130.00 |
| TDS: 4% of 55,575 | −2,223.00 |
| Health insurance | −1,000.00 |
| Professional tax | −200.00 |
| **Net pay** | **47,022.00** |

Days without an attendance entry count as paid working days. Only unpaid leave, absences and half days reduce pay.

Each allowance and deduction is either a fixed amount or a percentage (the `is_percentage` column). For deductions, `percent_of` says what the percentage applies to: `BASIC` for PF and `GROSS` for TDS. Allowances can be percentages of basic too, though the sample data uses fixed amounts.

**Simplifications.** Real EPF is worked out on basic plus DA, with a wage ceiling; here PF is 12% of basic. Real TDS comes from the income-tax slabs for the whole year; here HR sets a flat rate for each employee. Every month counts as 30 days.

## Who can do what

| Action | Admin | HR |
|---|:---:|:---:|
| Add and edit employees, their pay settings and attendance | ✓ | ✓ |
| Run payroll, view payslips, the register and reports | ✓ | ✓ |
| Mark salaries as paid | ✓ | |
| Delete an employee (only one with no paid payslips) | ✓ | |

## Payroll status

A payroll run saves each salary as **Pending**. Running the same period again recalculates the pending ones, for example after fixing attendance. An admin then marks salaries **Paid**, one at a time or all at once from the Payroll Register. Paid salaries are locked: later runs skip them.

For the same reason, an employee who has paid payslips can't be deleted, because the foreign key's `ON DELETE CASCADE` would delete those payslips too. Set the employee's status to *Terminated* instead.

## Database design

| # | Table | Columns (PK = primary key, FK = foreign key) |
|---|---|---|
| 1 | `departments` | dept_id PK, dept_name UNIQUE, location |
| 2 | `positions` | position_id PK, title UNIQUE, base_salary ≥ 0, hourly_overtime_rate ≥ 0 |
| 3 | `employees` | employee_id PK, first_name, last_name, email UNIQUE, phone, hire_date, dept_id FK, position_id FK, status (ACTIVE / ON_LEAVE / TERMINATED) |
| 4 | `users` | user_id PK, username UNIQUE, password_hash, role (ADMIN / HR), employee_id FK, is_active |
| 5 | `attendance` | attendance_id PK, employee_id FK, date, status, overtime_hours ≥ 0, notes, UNIQUE(employee_id, date) |
| 6 | `allowances` | allowance_id PK, name UNIQUE, description, is_percentage, default_value |
| 7 | `employee_allowances` | id PK, employee_id FK, allowance_id FK, custom_amount, UNIQUE(employee_id, allowance_id) |
| 8 | `deductions` | deduction_id PK, name UNIQUE, description, is_percentage, percent_of (BASIC / GROSS), default_value |
| 9 | `employee_deductions` | id PK, employee_id FK, deduction_id FK, custom_amount, UNIQUE(employee_id, deduction_id) |
| 10 | `payroll` | payroll_id PK, employee_id FK, period_start, period_end, working_days, days_present, unpaid_leave_days, base_salary, leave_deduction, overtime_hours, overtime_pay, total_allowances, gross_pay, total_deductions, net_pay, payment_status (PENDING / PAID), processed_at, paid_at, UNIQUE(employee_id, period_start, period_end) |
| 11 | `payroll_items` | item_id PK, payroll_id FK, item_type, item_name, amount |

Relationships:

- One **department** has many employees, and one **position** has many employees. Both use `ON DELETE RESTRICT`, so a department or position that still has employees can't be deleted.
- One **employee** has many attendance rows (one per day) and one payroll row per period.
- **Employees ↔ allowances** and **employees ↔ deductions** are many-to-many, through `employee_allowances` and `employee_deductions`. The master tables hold company defaults; the mapping tables hold each person's own amount or rate.
- One **payroll** row has many `payroll_items`, the itemised lines printed on the payslip.

Indexes on `employees(dept_id)`, `attendance(employee_id, date)`, `payroll(employee_id, period_start, period_end)` and `payroll(period_start, period_end)` speed up the common lookups.

## Using MySQL or XAMPP instead of SQLite

1. Start MySQL. With XAMPP, start MySQL in the XAMPP Control Panel.
2. In `config.py`, set `USE_MYSQL = True`. If your MySQL `root` user has a password, set it in `MYSQL_PASSWORD`.
3. Run `python database.py`. It creates the `employee_payroll_db` database with all tables and the sample data. Or, in phpMyAdmin, create a database named `employee_payroll_db` and import `schema_mysql.sql`, then `sample_data.sql`.
4. Run `python app.py`.

`schema.sql` (SQLite) and `schema_mysql.sql` hold the same tables. The only differences are `AUTO_INCREMENT` and how indexes are created. The app's queries are written once with `?` placeholders, and `database.py` converts them to `%s` for PyMySQL.

## Tests

```
python -m unittest test_payroll test_app_endpoints
```

There are 19 tests. They cover the salary formulas (including the worked example above), percentage PF and TDS, the Pending → Paid flow and locking, role checks, input validation, deleting employees, safe login redirects, debug mode and replacing an outdated database. They run on a temporary database, so your `payroll.db` is never touched.

## Project structure

```
app.py                    Flask routes: login, employees, attendance, payroll, reports
config.py                 Settings: database choice, MySQL login, company details
database.py               Connections, query helpers, creating and seeding the database
schema.sql                Tables for SQLite
schema_mysql.sql          The same tables for MySQL
sample_data.sql           Sample departments, employees, attendance and payroll
models/
  employee.py             Employees, departments and positions
  attendance.py           Daily attendance and monthly totals
  allowance_deduction.py  Each employee's allowances and deductions
  payroll.py              Salary calculation, payroll runs, approval, report queries
templates/                HTML pages (Jinja2)
static/css/style.css      Styles, including the print layout for payslips
static/js/main.js         Table search, live pay-setting totals, print button
test_payroll.py           Tests for the salary calculation
test_app_endpoints.py     Tests for the web pages
run.bat                   One-click start on Windows
```

## Report queries

**Payroll register for a month** (joins four tables):

```sql
SELECT p.payroll_id, e.first_name, e.last_name, d.dept_name, pos.title,
       p.base_salary, p.leave_deduction, p.overtime_pay, p.total_allowances,
       p.gross_pay, p.total_deductions, p.net_pay, p.payment_status
FROM payroll p
JOIN employees e ON p.employee_id = e.employee_id
JOIN departments d ON e.dept_id = d.dept_id
JOIN positions pos ON e.position_id = pos.position_id
WHERE p.period_start = '2026-09-01' AND p.period_end = '2026-09-30'
ORDER BY p.payroll_id;
```

**Salary cost per department** (`GROUP BY` with `SUM` and `COUNT`):

```sql
SELECT d.dept_name,
       COUNT(DISTINCT p.employee_id) AS employees_paid,
       SUM(p.gross_pay) AS total_gross,
       SUM(p.total_deductions) AS total_deductions,
       SUM(p.net_pay) AS total_net
FROM departments d
JOIN employees e ON d.dept_id = e.dept_id
JOIN payroll p ON e.employee_id = p.employee_id
GROUP BY d.dept_id, d.dept_name
ORDER BY total_net DESC;
```

**Yearly earnings per employee** (a date range, which works in both SQLite and MySQL):

```sql
SELECT e.employee_id, e.first_name, e.last_name,
       COUNT(p.payroll_id) AS months_paid,
       SUM(p.gross_pay) AS yearly_gross,
       SUM(p.total_deductions) AS yearly_deductions,
       SUM(p.net_pay) AS yearly_net
FROM employees e
JOIN payroll p ON e.employee_id = p.employee_id
WHERE p.period_start BETWEEN '2026-01-01' AND '2026-12-31'
GROUP BY e.employee_id, e.first_name, e.last_name
ORDER BY yearly_net DESC;
```

## Viva notes

**Why is the database in 3NF?**
Every column holds one value (1NF). Every non-key column depends on the whole primary key (2NF). No column depends on another non-key column (3NF). For example, a department's location is stored once in `departments`, not repeated for every employee.

**What do the foreign key rules do?**
`ON DELETE RESTRICT` on departments and positions stops you deleting one that still has employees. `ON DELETE CASCADE` on attendance, payroll and payroll items removes an employee's rows with them, which is why the app refuses to delete employees who have paid payslips.

**Why separate master and employee allowance tables?**
It is a many-to-many relationship. The master table holds the company default (for example PF at 12%), and the mapping table holds one person's own value (for example a TDS rate of 7.5%) without changing the default for everyone.

**Why does `deductions` have `percent_of`?**
PF and TDS are both percentages, but of different things: PF of basic pay, TDS of gross pay. Storing the base in a column keeps the calculation generic, and payroll software works the same way.

**Why can't a paid salary change?**
Once money has been paid, the record is the proof of what was paid. Payroll runs skip PAID rows, and only an admin can move a salary from PENDING to PAID. HR prepares payroll and the admin approves it, so no single person does both.

**How are passwords stored?**
As salted scrypt hashes from Werkzeug (`generate_password_hash`). At login, `check_password_hash` compares the typed password with the stored hash.

**How does one codebase support SQLite and MySQL?**
All SQL is written in standard syntax with `?` placeholders. `database.py` picks the driver from `config.py` and converts placeholders for MySQL, and there is one schema file for each database.

## License

[MIT](LICENSE)
