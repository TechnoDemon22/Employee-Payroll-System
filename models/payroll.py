from config import Config
from database import query_db, execute_db
from models.attendance import get_attendance_summary_for_period
from models.allowance_deduction import get_employee_allowances, get_employee_deductions
from models.employee import get_employee_by_id

def calculate_employee_payroll(employee_id, period_start, period_end):
    """
    Core Business Logic: Calculates Gross Pay, Allowances, Overtime, Deductions & Net Pay.
    
    Formulas:
    1. Daily Rate = Base Salary / Standard Working Days (30)
    2. Leave Deduction = Unpaid Leave Days * Daily Rate
    3. Overtime Pay = Overtime Hours * Hourly Overtime Rate * Overtime Multiplier (1.5)
    4. Total Allowances = Sum of all individual employee allowances
    5. Gross Pay = (Base Salary - Leave Deduction) + Overtime Pay + Total Allowances
    6. Total Deductions = Sum of all individual employee deductions
    7. Net Pay = Gross Pay - Total Deductions
    """
    employee = get_employee_by_id(employee_id)
    if not employee:
        raise ValueError(f"Employee ID {employee_id} not found.")

    base_salary = float(employee['base_salary'] or 0.0)
    hourly_ot_rate = float(employee['hourly_overtime_rate'] or 0.0)
    working_days = Config.STANDARD_WORKING_DAYS
    
    # 1. Attendance aggregation
    att_summary = get_attendance_summary_for_period(employee_id, period_start, period_end)
    days_present = att_summary['days_present']
    unpaid_leave_days = att_summary['unpaid_leave_days']
    overtime_hours = att_summary['total_overtime_hours']
    
    # 2. Daily rate & leave deduction
    daily_rate = round(base_salary / working_days, 2)
    leave_deduction = round(unpaid_leave_days * daily_rate, 2)
    
    # Base earned after leave penalty
    earned_base = max(0.0, round(base_salary - leave_deduction, 2))
    
    # 3. Overtime calculation
    overtime_pay = round(overtime_hours * hourly_ot_rate * Config.OVERTIME_MULTIPLIER, 2)
    
    # 4. Allowances calculation
    allowance_records = get_employee_allowances(employee_id)
    total_allowances = 0.0
    itemized_allowances = []
    for a in allowance_records:
        amt = float(a['amount'] or 0.0)
        total_allowances += amt
        itemized_allowances.append({
            'name': a['name'],
            'amount': amt
        })
    total_allowances = round(total_allowances, 2)
    
    # 5. Gross Pay
    gross_pay = round(earned_base + overtime_pay + total_allowances, 2)
    
    # 6. Deductions calculation
    deduction_records = get_employee_deductions(employee_id)
    total_deductions = 0.0
    itemized_deductions = []
    for d in deduction_records:
        amt = float(d['amount'] or 0.0)
        total_deductions += amt
        itemized_deductions.append({
            'name': d['name'],
            'amount': amt
        })
    total_deductions = round(total_deductions, 2)
    
    # 7. Net Pay
    net_pay = max(0.0, round(gross_pay - total_deductions, 2))
    
    return {
        'employee_id': employee_id,
        'period_start': period_start,
        'period_end': period_end,
        'working_days': working_days,
        'days_present': days_present,
        'unpaid_leave_days': unpaid_leave_days,
        'base_salary': base_salary,
        'daily_rate': daily_rate,
        'leave_deduction': leave_deduction,
        'earned_base': earned_base,
        'overtime_hours': overtime_hours,
        'hourly_ot_rate': hourly_ot_rate,
        'overtime_pay': overtime_pay,
        'total_allowances': total_allowances,
        'gross_pay': gross_pay,
        'total_deductions': total_deductions,
        'net_pay': net_pay,
        'itemized_allowances': itemized_allowances,
        'itemized_deductions': itemized_deductions
    }

def process_payroll_for_period(period_start, period_end, dept_id=None):
    """
    Executes payroll processing for all active employees (or filtered by department).
    Saves records to 'payroll' and itemized details to 'payroll_items'.
    """
    sql = "SELECT employee_id FROM employees WHERE status = 'ACTIVE'"
    params = []
    if dept_id and dept_id != 'ALL':
        sql += " AND dept_id = ?"
        params.append(dept_id)
        
    employees = query_db(sql, tuple(params))
    processed_count = 0
    
    for emp in employees:
        emp_id = emp['employee_id']
        calc = calculate_employee_payroll(emp_id, period_start, period_end)
        
        # Check if payroll already exists for this period
        existing = query_db(
            "SELECT payroll_id FROM payroll WHERE employee_id = ? AND period_start = ? AND period_end = ?",
            (emp_id, period_start, period_end),
            one=True
        )
        
        if existing:
            payroll_id = existing['payroll_id']
            # Update existing
            update_sql = """
                UPDATE payroll
                SET working_days = ?, days_present = ?, unpaid_leave_days = ?,
                    base_salary = ?, leave_deduction = ?, overtime_hours = ?,
                    overtime_pay = ?, total_allowances = ?, gross_pay = ?,
                    total_deductions = ?, net_pay = ?, payment_status = 'PAID',
                    processed_at = CURRENT_TIMESTAMP
                WHERE payroll_id = ?
            """
            execute_db(update_sql, (
                calc['working_days'], calc['days_present'], calc['unpaid_leave_days'],
                calc['base_salary'], calc['leave_deduction'], calc['overtime_hours'],
                calc['overtime_pay'], calc['total_allowances'], calc['gross_pay'],
                calc['total_deductions'], calc['net_pay'], payroll_id
            ))
            # Delete old items and re-insert
            execute_db("DELETE FROM payroll_items WHERE payroll_id = ?", (payroll_id,))
        else:
            insert_sql = """
                INSERT INTO payroll (
                    employee_id, period_start, period_end, working_days,
                    days_present, unpaid_leave_days, base_salary, leave_deduction,
                    overtime_hours, overtime_pay, total_allowances, gross_pay,
                    total_deductions, net_pay, payment_status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'PAID')
            """
            payroll_id = execute_db(insert_sql, (
                emp_id, period_start, period_end, calc['working_days'],
                calc['days_present'], calc['unpaid_leave_days'], calc['base_salary'],
                calc['leave_deduction'], calc['overtime_hours'], calc['overtime_pay'],
                calc['total_allowances'], calc['gross_pay'], calc['total_deductions'],
                calc['net_pay']
            ))
            
        # Insert itemized breakdown
        # 1. Allowances
        for a in calc['itemized_allowances']:
            execute_db(
                "INSERT INTO payroll_items (payroll_id, item_type, item_name, amount) VALUES (?, 'ALLOWANCE', ?, ?)",
                (payroll_id, a['name'], a['amount'])
            )
        # 2. Overtime
        if calc['overtime_pay'] > 0:
            execute_db(
                "INSERT INTO payroll_items (payroll_id, item_type, item_name, amount) VALUES (?, 'OVERTIME', ?, ?)",
                (payroll_id, f"Overtime Pay ({calc['overtime_hours']} hrs @ 1.5x)", calc['overtime_pay'])
            )
        # 3. Leave Penalty
        if calc['leave_deduction'] > 0:
            execute_db(
                "INSERT INTO payroll_items (payroll_id, item_type, item_name, amount) VALUES (?, 'LEAVE_PENALTY', ?, ?)",
                (payroll_id, f"Unpaid Leave Deduction ({calc['unpaid_leave_days']} days)", calc['leave_deduction'])
            )
        # 4. Deductions
        for d in calc['itemized_deductions']:
            execute_db(
                "INSERT INTO payroll_items (payroll_id, item_type, item_name, amount) VALUES (?, 'DEDUCTION', ?, ?)",
                (payroll_id, d['name'], d['amount'])
            )
            
        processed_count += 1
        
    return processed_count

def get_payroll_register(period_start=None, period_end=None, dept_id=None):
    """Fetch payroll records joined with employee, position, and department details."""
    sql = """
        SELECT p.*, e.first_name, e.last_name, e.email, d.dept_name, pos.title as position_title
        FROM payroll p
        JOIN employees e ON p.employee_id = e.employee_id
        JOIN departments d ON e.dept_id = d.dept_id
        JOIN positions pos ON e.position_id = pos.position_id
        WHERE 1=1
    """
    params = []
    if period_start and period_end:
        sql += " AND p.period_start = ? AND p.period_end = ?"
        params.extend([period_start, period_end])
    if dept_id and dept_id != 'ALL':
        sql += " AND e.dept_id = ?"
        params.append(dept_id)
        
    sql += " ORDER BY p.period_start DESC, p.payroll_id DESC"
    return query_db(sql, tuple(params))

def get_payslip_detail(payroll_id):
    """Retrieve all data required to render a formal, printable payslip."""
    sql = """
        SELECT p.*, e.first_name, e.last_name, e.email, e.phone, e.hire_date,
               d.dept_name, d.location as dept_location,
               pos.title as position_title
        FROM payroll p
        JOIN employees e ON p.employee_id = e.employee_id
        JOIN departments d ON e.dept_id = d.dept_id
        JOIN positions pos ON e.position_id = pos.position_id
        WHERE p.payroll_id = ?
    """
    header = query_db(sql, (payroll_id,), one=True)
    if not header:
        return None
        
    items = query_db(
        "SELECT * FROM payroll_items WHERE payroll_id = ? ORDER BY item_type, item_id",
        (payroll_id,)
    )
    
    earnings = [it for it in items if it['item_type'] in ('ALLOWANCE', 'OVERTIME')]
    deductions = [it for it in items if it['item_type'] in ('DEDUCTION', 'LEAVE_PENALTY')]
    
    return {
        'payroll': header,
        'earnings': earnings,
        'deductions': deductions,
        'company': {
            'name': Config.COMPANY_NAME,
            'address': Config.COMPANY_ADDRESS,
            'email': Config.COMPANY_EMAIL
        }
    }

def get_department_salary_report(period_start=None, period_end=None):
    """
    Query for Department-wise salary expense report.
    Returns: department name, total employees, sum of gross, deductions, and net pay.
    """
    sql = """
        SELECT d.dept_name,
               COUNT(p.payroll_id) as total_employees,
               SUM(p.base_salary) as total_base_salary,
               SUM(p.overtime_pay) as total_overtime_pay,
               SUM(p.total_allowances) as total_allowances,
               SUM(p.gross_pay) as total_gross_pay,
               SUM(p.total_deductions) as total_deductions,
               SUM(p.net_pay) as total_net_pay
        FROM departments d
        LEFT JOIN employees e ON d.dept_id = e.dept_id
        LEFT JOIN payroll p ON e.employee_id = p.employee_id
    """
    params = []
    if period_start and period_end:
        sql += " AND p.period_start = ? AND p.period_end = ?"
        params.extend([period_start, period_end])
        
    sql += " GROUP BY d.dept_id, d.dept_name ORDER BY total_net_pay DESC"
    return query_db(sql, tuple(params))

def get_employee_yearly_report(year):
    """
    Query for employee-wise yearly total earnings and deductions.
    Extracts records matching the specified calendar year.
    """
    sql = """
        SELECT e.employee_id, e.first_name, e.last_name, d.dept_name, pos.title as position_title,
               COUNT(p.payroll_id) as periods_processed,
               SUM(p.gross_pay) as yearly_gross_pay,
               SUM(p.total_deductions) as yearly_deductions,
               SUM(p.net_pay) as yearly_net_pay
        FROM employees e
        JOIN departments d ON e.dept_id = d.dept_id
        JOIN positions pos ON e.position_id = pos.position_id
        JOIN payroll p ON e.employee_id = p.employee_id
        WHERE strftime('%Y', p.period_start) = ?
        GROUP BY e.employee_id, e.first_name, e.last_name, d.dept_name, pos.title
        ORDER BY yearly_net_pay DESC
    """
    return query_db(sql, (str(year),))
