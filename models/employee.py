from database import query_db, execute_db

def get_all_employees(status=None, search=None):
    """Fetch all employees with department name and position title."""
    sql = """
        SELECT e.*, d.dept_name, p.title as position_title, p.base_salary, p.hourly_overtime_rate
        FROM employees e
        JOIN departments d ON e.dept_id = d.dept_id
        JOIN positions p ON e.position_id = p.position_id
        WHERE 1=1
    """
    params = []
    if status and status != 'ALL':
        sql += " AND e.status = ?"
        params.append(status)
    if search:
        sql += " AND (e.first_name LIKE ? OR e.last_name LIKE ? OR e.email LIKE ? OR d.dept_name LIKE ?)"
        wildcard = f"%{search}%"
        params.extend([wildcard, wildcard, wildcard, wildcard])
        
    sql += " ORDER BY e.employee_id ASC"
    return query_db(sql, tuple(params))

def get_employee_by_id(emp_id):
    """Retrieve full employee details by employee_id."""
    sql = """
        SELECT e.*, d.dept_name, p.title as position_title, p.base_salary, p.hourly_overtime_rate
        FROM employees e
        JOIN departments d ON e.dept_id = d.dept_id
        JOIN positions p ON e.position_id = p.position_id
        WHERE e.employee_id = ?
    """
    return query_db(sql, (emp_id,), one=True)

def create_employee(first_name, last_name, email, phone, hire_date, dept_id, position_id, status='ACTIVE'):
    """Insert a new employee record and assign default master allowances/deductions."""
    sql = """
        INSERT INTO employees (first_name, last_name, email, phone, hire_date, dept_id, position_id, status)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """
    emp_id = execute_db(sql, (first_name, last_name, email, phone, hire_date, dept_id, position_id, status))
    
    # Automatically map default master allowances to the new employee
    allowances = query_db("SELECT allowance_id, default_value FROM allowances")
    for a in allowances:
        execute_db(
            "INSERT INTO employee_allowances (employee_id, allowance_id, custom_amount) VALUES (?, ?, ?)",
            (emp_id, a['allowance_id'], a['default_value'])
        )
        
    # Automatically map default master deductions to the new employee
    deductions = query_db("SELECT deduction_id, default_value FROM deductions")
    for d in deductions:
        execute_db(
            "INSERT INTO employee_deductions (employee_id, deduction_id, custom_amount) VALUES (?, ?, ?)",
            (emp_id, d['deduction_id'], d['default_value'])
        )
        
    return emp_id

def update_employee(emp_id, first_name, last_name, email, phone, hire_date, dept_id, position_id, status):
    """Update existing employee details."""
    sql = """
        UPDATE employees
        SET first_name = ?, last_name = ?, email = ?, phone = ?, hire_date = ?,
            dept_id = ?, position_id = ?, status = ?
        WHERE employee_id = ?
    """
    execute_db(sql, (first_name, last_name, email, phone, hire_date, dept_id, position_id, status, emp_id))

def delete_employee(emp_id):
    """Delete an employee or set status to TERMINATED."""
    # We can delete directly because cascade rules clean up payroll and attendance
    sql = "DELETE FROM employees WHERE employee_id = ?"
    execute_db(sql, (emp_id,))

def get_all_departments():
    """Fetch all departments."""
    return query_db("SELECT * FROM departments ORDER BY dept_name ASC")

def get_all_positions():
    """Fetch all job positions with base salaries."""
    return query_db("SELECT * FROM positions ORDER BY base_salary ASC")
