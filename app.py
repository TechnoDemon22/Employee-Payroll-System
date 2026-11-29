import os
import math
from functools import wraps
from datetime import datetime, date
from flask import Flask, render_template, request, redirect, url_for, session, flash, g
from werkzeug.security import check_password_hash, generate_password_hash

from config import Config
from database import close_db, query_db, execute_db, init_db, database_exists
from models.employee import (
    get_all_employees, get_employee_by_id, create_employee,
    update_employee, delete_employee, get_all_departments, get_all_positions
)
from models.attendance import get_attendance_for_date, mark_single_attendance
from models.allowance_deduction import (
    get_employee_allowances, get_employee_deductions,
    update_employee_allowance, update_employee_deduction
)
from models.payroll import (
    process_payroll_for_period, get_payroll_register,
    get_payslip_detail, get_department_salary_report, get_employee_yearly_report,
    mark_payroll_paid, mark_all_pending_paid
)

app = Flask(__name__)
app.config.from_object(Config)

# Register teardown to automatically close database connections
app.teardown_appcontext(close_db)

# ============================================================================
# AUTHENTICATION & ACCESS CONTROL
# ============================================================================
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please sign in to access this page.', 'warning')
            # Remember the page as a path inside this app (e.g. /employees)
            return redirect(url_for('login', next=request.full_path.rstrip('?')))
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if session.get('role') != 'ADMIN':
            flash('Access restricted: Administrator privileges required.', 'danger')
            return redirect(url_for('dashboard'))
        return f(*args, **kwargs)
    return decorated_function

def safe_next_url(target, default='dashboard'):
    """Only follow a 'next' link to a page inside this app, never to another website."""
    if (target and target.isprintable() and target.startswith('/')
            and not target.startswith('//') and '\\' not in target):
        return target
    return url_for(default)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()

        user = query_db(
            "SELECT * FROM users WHERE username = ? AND is_active = 1",
            (username,),
            one=True
        )

        if user and check_password_hash(user['password_hash'], password):
            session.clear()
            session['user_id'] = user['user_id']
            session['username'] = user['username']
            session['role'] = user['role']
            session['employee_id'] = user['employee_id']
            flash(f"Welcome back, {user['username']}! ({user['role']} session)", 'success')
            return redirect(safe_next_url(request.args.get('next')))
        else:
            flash('Invalid username or password. Please verify credentials.', 'danger')

    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('You have been securely signed out.', 'info')
    return redirect(url_for('login'))

# ============================================================================
# DASHBOARD
# ============================================================================
@app.route('/')
@app.route('/dashboard')
@login_required
def dashboard():
    # Compute system stats
    active_emp = query_db("SELECT COUNT(*) as cnt FROM employees WHERE status = 'ACTIVE'", one=True)['cnt']
    dept_cnt = query_db("SELECT COUNT(*) as cnt FROM departments", one=True)['cnt']
    # Only approved (PAID) salaries count as disbursed
    total_disbursed_res = query_db(
        "SELECT COALESCE(SUM(net_pay), 0.0) as total FROM payroll WHERE payment_status = 'PAID'", one=True
    )['total']
    pending_cnt = query_db("SELECT COUNT(*) as cnt FROM payroll WHERE payment_status = 'PENDING'", one=True)['cnt']
    
    stats = {
        'active_employees': active_emp,
        'departments_count': dept_cnt,
        'total_disbursed': float(total_disbursed_res or 0.0),
        'pending_count': pending_cnt
    }
    
    recent_payrolls = get_payroll_register()[:5]
    
    return render_template(
        'dashboard.html',
        stats=stats,
        recent_payrolls=recent_payrolls,
        active_page='dashboard'
    )

# ============================================================================
# EMPLOYEE MANAGEMENT (CRUD)
# ============================================================================
@app.route('/employees')
@login_required
def employees_list():
    status = request.args.get('status', 'ALL')
    search = request.args.get('q', '').strip()
    employees = get_all_employees(status=status, search=search)
    return render_template(
        'employees/list.html',
        employees=employees,
        current_status=status,
        search_query=search,
        active_page='employees'
    )

@app.route('/employees/add', methods=['GET', 'POST'])
@login_required
def employee_add():
    if request.method == 'POST':
        first_name = request.form.get('first_name', '').strip()
        last_name = request.form.get('last_name', '').strip()
        email = request.form.get('email', '').strip()
        phone = request.form.get('phone', '').strip()
        hire_date = request.form.get('hire_date')
        status = request.form.get('status', 'ACTIVE')
        dept_id = request.form.get('dept_id')
        position_id = request.form.get('position_id')

        # Check duplicate email
        existing = query_db("SELECT employee_id FROM employees WHERE email = ?", (email,), one=True)
        if existing:
            flash(f"Error: An employee with email '{email}' already exists.", 'danger')
            return redirect(url_for('employee_add'))

        try:
            emp_id = create_employee(
                first_name, last_name, email, phone, hire_date, dept_id, position_id, status
            )
            flash(f"Employee {first_name} {last_name} created successfully (ID: #{emp_id}) with default salary structure.", 'success')
            return redirect(url_for('employees_list'))
        except Exception as e:
            flash(f"Database error while creating employee: {str(e)}", 'danger')

    departments = get_all_departments()
    positions = get_all_positions()
    return render_template(
        'employees/form.html',
        employee=None,
        departments=departments,
        positions=positions,
        active_page='employees'
    )

@app.route('/employees/edit/<int:emp_id>', methods=['GET', 'POST'])
@login_required
def employee_edit(emp_id):
    employee = get_employee_by_id(emp_id)
    if not employee:
        flash(f"Employee #{emp_id} not found.", 'danger')
        return redirect(url_for('employees_list'))

    if request.method == 'POST':
        first_name = request.form.get('first_name', '').strip()
        last_name = request.form.get('last_name', '').strip()
        email = request.form.get('email', '').strip()
        phone = request.form.get('phone', '').strip()
        hire_date = request.form.get('hire_date')
        status = request.form.get('status', 'ACTIVE')
        dept_id = request.form.get('dept_id')
        position_id = request.form.get('position_id')

        # Check duplicate email for another employee
        existing = query_db("SELECT employee_id FROM employees WHERE email = ? AND employee_id != ?", (email, emp_id), one=True)
        if existing:
            flash(f"Error: Email '{email}' is already in use by another employee.", 'danger')
            return redirect(url_for('employee_edit', emp_id=emp_id))

        try:
            update_employee(emp_id, first_name, last_name, email, phone, hire_date, dept_id, position_id, status)
            flash(f"Employee #{emp_id} ({first_name} {last_name}) updated successfully.", 'success')
            return redirect(url_for('employees_list'))
        except Exception as e:
            flash(f"Database error while updating employee: {str(e)}", 'danger')

    departments = get_all_departments()
    positions = get_all_positions()
    return render_template(
        'employees/form.html',
        employee=employee,
        departments=departments,
        positions=positions,
        active_page='employees'
    )

@app.route('/employees/delete/<int:emp_id>', methods=['POST'])
@login_required
@admin_required
def employee_delete(emp_id):
    emp = get_employee_by_id(emp_id)
    paid = query_db(
        "SELECT COUNT(*) as cnt FROM payroll WHERE employee_id = ? AND payment_status = 'PAID'", (emp_id,), one=True
    )['cnt']
    if emp and paid:
        # Deleting would also delete their paid payslips (ON DELETE CASCADE)
        flash(f"{emp['first_name']} {emp['last_name']} has {paid} paid payslip(s), so the record is kept. "
              "Edit the employee and set the status to Terminated instead.", 'warning')
    elif emp:
        delete_employee(emp_id)
        flash(f"Employee #{emp_id} ({emp['first_name']} {emp['last_name']}) removed from database.", 'info')
    else:
        flash("Employee record not found.", 'warning')
    return redirect(url_for('employees_list'))

# ============================================================================
# SALARY STRUCTURE CONFIGURATION (ALLOWANCES & DEDUCTIONS)
# ============================================================================
@app.route('/employees/<int:emp_id>/allowances-deductions', methods=['GET', 'POST'])
@login_required
def employee_allowances_config(emp_id):
    employee = get_employee_by_id(emp_id)
    if not employee:
        flash(f"Employee #{emp_id} not found.", 'danger')
        return redirect(url_for('employees_list'))

    if request.method == 'POST':
        # Read and check every value first, so a bad entry saves nothing
        allowance_values, deduction_values, errors = [], [], []
        for prefix, items, values in (
            ('allowance', get_employee_allowances(emp_id), allowance_values),
            ('deduction', get_employee_deductions(emp_id), deduction_values),
        ):
            for item in items:
                item_id = item[f'{prefix}_id']
                try:
                    val = float(request.form.get(f"{prefix}_{item_id}", 0.0) or 0.0)
                    if not math.isfinite(val):
                        raise ValueError
                except ValueError:
                    errors.append(f"{item['name']}: enter a number.")
                    continue
                if val < 0:
                    errors.append(f"{item['name']}: cannot be negative.")
                elif item['is_percentage'] and val > 100:
                    errors.append(f"{item['name']}: a percentage cannot be more than 100.")
                else:
                    values.append((item_id, val))

        if errors:
            flash("Nothing was saved. " + " ".join(errors), 'danger')
            return redirect(url_for('employee_allowances_config', emp_id=emp_id))

        for allowance_id, val in allowance_values:
            update_employee_allowance(emp_id, allowance_id, val)
        for deduction_id, val in deduction_values:
            update_employee_deduction(emp_id, deduction_id, val)

        flash(f"Custom salary allowances and deductions saved for {employee['first_name']} {employee['last_name']}.", 'success')
        return redirect(url_for('employee_allowances_config', emp_id=emp_id))

    allowances = get_employee_allowances(emp_id)
    deductions = get_employee_deductions(emp_id)

    return render_template(
        'allowances_deductions/employee_config.html',
        employee=employee,
        allowances=allowances,
        deductions=deductions,
        active_page='employees'
    )

# ============================================================================
# ATTENDANCE TRACKING
# ============================================================================
@app.route('/attendance')
@login_required
def attendance_index():
    selected_date = request.args.get('date')
    if not selected_date:
        # Default to a representative date from sample or current date
        selected_date = date.today().strftime('%Y-%m-%d')

    attendance_list = get_attendance_for_date(selected_date)
    return render_template(
        'attendance/index.html',
        attendance_list=attendance_list,
        selected_date=selected_date,
        active_page='attendance'
    )

@app.route('/attendance/save', methods=['POST'])
@login_required
def attendance_save_roster():
    target_date = request.form.get('date')
    employees = query_db("SELECT employee_id FROM employees WHERE status = 'ACTIVE'")

    count = 0
    for emp in employees:
        emp_id = emp['employee_id']
        status = request.form.get(f'status_{emp_id}', 'PRESENT')
        ot_val = float(request.form.get(f'overtime_{emp_id}', 0.0) or 0.0)
        notes = request.form.get(f'notes_{emp_id}', '').strip()

        mark_single_attendance(emp_id, target_date, status, ot_val, notes)
        count += 1

    flash(f"Successfully recorded shift attendance for {count} employees on {target_date}.", 'success')
    return redirect(url_for('attendance_index', date=target_date))

# ============================================================================
# PAYROLL ENGINE & PAYSLIPS
# ============================================================================
@app.route('/payroll/run', methods=['GET', 'POST'])
@login_required
def payroll_run():
    if request.method == 'POST':
        period_start = request.form.get('period_start')
        period_end = request.form.get('period_end')
        dept_id = request.form.get('dept_id', 'ALL')

        if not period_start or not period_end:
            flash("Please specify both Period Start and Period End dates.", 'danger')
            return redirect(url_for('payroll_run'))

        if period_start > period_end:
            flash("Invalid date range: Period Start cannot be after Period End.", 'danger')
            return redirect(url_for('payroll_run'))

        processed, skipped_paid = process_payroll_for_period(period_start, period_end, dept_id=dept_id)
        message = (f"Payroll calculated for {processed} employee(s) for {period_start} to {period_end}. "
                   "They are pending until an admin marks them paid.")
        if skipped_paid:
            message += f" {skipped_paid} already-paid salary record(s) were left unchanged."
        flash(message, 'success')
        return redirect(url_for('payroll_register'))

    departments = get_all_departments()
    # Default billing period: current month
    today = date.today()
    default_start = today.replace(day=1).strftime('%Y-%m-%d')
    default_end = today.strftime('%Y-%m-%d')

    return render_template(
        'payroll/run.html',
        departments=departments,
        default_start=default_start,
        default_end=default_end,
        active_page='payroll_run'
    )

@app.route('/payroll/register')
@login_required
def payroll_register():
    period_start = request.args.get('start')
    period_end = request.args.get('end')
    dept_id = request.args.get('dept_id')

    records = get_payroll_register(period_start, period_end, dept_id)
    pending_total = query_db("SELECT COUNT(*) as cnt FROM payroll WHERE payment_status = 'PENDING'", one=True)['cnt']
    return render_template(
        'payroll/register.html',
        records=records,
        pending_total=pending_total,
        active_page='payroll_register'
    )

@app.route('/payroll/<int:payroll_id>/mark-paid', methods=['POST'])
@login_required
@admin_required
def payroll_mark_paid(payroll_id):
    if mark_payroll_paid(payroll_id):
        flash(f"Payroll record #{payroll_id} approved and marked as paid.", 'success')
    else:
        flash(f"Payroll record #{payroll_id} is not pending, so nothing changed.", 'warning')
    # Go back to the page the button was on (register, payslip or dashboard)
    return redirect(safe_next_url(request.form.get('next'), 'payroll_register'))

@app.route('/payroll/mark-all-paid', methods=['POST'])
@login_required
@admin_required
def payroll_mark_all_paid():
    count = mark_all_pending_paid()
    if count:
        flash(f"{count} pending salary record(s) approved and marked as paid.", 'success')
    else:
        flash("There are no pending salary records to approve.", 'info')
    return redirect(url_for('payroll_register'))

@app.route('/payroll/payslip/<int:payroll_id>')
@login_required
def payroll_payslip(payroll_id):
    slip = get_payslip_detail(payroll_id)
    if not slip:
        flash(f"Payslip with ID #{payroll_id} not found.", 'danger')
        return redirect(url_for('payroll_register'))

    return render_template(
        'payroll/payslip.html',
        slip=slip,
        active_page='payroll_register'
    )

# ============================================================================
# REPORTS & ANALYTICS
# ============================================================================
@app.route('/reports')
@login_required
def reports_index():
    year = request.args.get('year', '2026')
    dept_reports = get_department_salary_report()
    yearly_reports = get_employee_yearly_report(year)

    return render_template(
        'reports/index.html',
        dept_reports=dept_reports,
        yearly_reports=yearly_reports,
        current_year=year,
        active_page='reports'
    )

# ============================================================================
# APPLICATION BOOTSTRAPPER
# ============================================================================
if __name__ == '__main__':
    # Ensure database is initialized before serving requests
    if not database_exists():
        init_db(seed=True)
    print("\n" + "="*70)
    print(" APEX EMPLOYEE PAYROLL SYSTEM - WEB PORTAL READY")
    print(f" Database: {'MySQL' if Config.USE_MYSQL else 'SQLite'}   Debug mode: {'ON' if Config.DEBUG else 'off'}")
    print(" Local URL: http://127.0.0.1:5000")
    print(" Default Login: admin / admin123  (or hr_manager / hr123)")
    print("="*70 + "\n")
    app.run(debug=Config.DEBUG, host='127.0.0.1', port=5000)
