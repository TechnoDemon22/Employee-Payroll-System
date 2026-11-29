from database import query_db, execute_db

def get_all_allowances():
    """Fetch all master allowances."""
    return query_db("SELECT * FROM allowances ORDER BY allowance_id ASC")

def get_all_deductions():
    """Fetch all master deductions."""
    return query_db("SELECT * FROM deductions ORDER BY deduction_id ASC")

def get_employee_allowances(emp_id):
    """
    Get all master allowances for an employee with their configured custom amount.
    If not yet assigned, defaults to the master default_value.
    For percentage allowances, 'amount' is a percentage of basic salary, not rupees.
    """
    sql = """
        SELECT a.allowance_id, a.name, a.description, a.default_value,
               a.is_percentage, 'BASIC' as percent_of,
               COALESCE(ea.custom_amount, a.default_value) as amount,
               CASE WHEN ea.id IS NOT NULL THEN 1 ELSE 0 END as is_assigned
        FROM allowances a
        LEFT JOIN employee_allowances ea ON a.allowance_id = ea.allowance_id AND ea.employee_id = ?
        ORDER BY a.allowance_id ASC
    """
    return query_db(sql, (emp_id,))

def get_employee_deductions(emp_id):
    """
    Get all master deductions for an employee with their configured custom amount.
    If not yet assigned, defaults to the master default_value.
    For percentage deductions, 'amount' is a percentage of the base named in
    percent_of (BASIC for PF, GROSS for TDS), not rupees.
    """
    sql = """
        SELECT d.deduction_id, d.name, d.description, d.default_value,
               d.is_percentage, d.percent_of,
               COALESCE(ed.custom_amount, d.default_value) as amount,
               CASE WHEN ed.id IS NOT NULL THEN 1 ELSE 0 END as is_assigned
        FROM deductions d
        LEFT JOIN employee_deductions ed ON d.deduction_id = ed.deduction_id AND ed.employee_id = ?
        ORDER BY d.deduction_id ASC
    """
    return query_db(sql, (emp_id,))

def update_employee_allowance(emp_id, allowance_id, amount):
    """Update or insert employee custom allowance amount."""
    existing = query_db(
        "SELECT id FROM employee_allowances WHERE employee_id = ? AND allowance_id = ?",
        (emp_id, allowance_id),
        one=True
    )
    if existing:
        execute_db(
            "UPDATE employee_allowances SET custom_amount = ? WHERE id = ?",
            (amount, existing['id'])
        )
    else:
        execute_db(
            "INSERT INTO employee_allowances (employee_id, allowance_id, custom_amount) VALUES (?, ?, ?)",
            (emp_id, allowance_id, amount)
        )

def update_employee_deduction(emp_id, deduction_id, amount):
    """Update or insert employee custom deduction amount."""
    existing = query_db(
        "SELECT id FROM employee_deductions WHERE employee_id = ? AND deduction_id = ?",
        (emp_id, deduction_id),
        one=True
    )
    if existing:
        execute_db(
            "UPDATE employee_deductions SET custom_amount = ? WHERE id = ?",
            (amount, existing['id'])
        )
    else:
        execute_db(
            "INSERT INTO employee_deductions (employee_id, deduction_id, custom_amount) VALUES (?, ?, ?)",
            (emp_id, deduction_id, amount)
        )
