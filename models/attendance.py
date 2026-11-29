from database import query_db, execute_db

def get_attendance_for_date(target_date):
    """
    Fetch attendance for all active employees on a specific date.
    Returns employee details merged with their attendance status (if marked).
    """
    sql = """
        SELECT e.employee_id, e.first_name, e.last_name, d.dept_name, p.title as position_title,
               a.attendance_id, a.date, 
               COALESCE(a.status, 'UNMARKED') as status,
               COALESCE(a.overtime_hours, 0.0) as overtime_hours,
               COALESCE(a.notes, '') as notes
        FROM employees e
        JOIN departments d ON e.dept_id = d.dept_id
        JOIN positions p ON e.position_id = p.position_id
        LEFT JOIN attendance a ON e.employee_id = a.employee_id AND a.date = ?
        WHERE e.status = 'ACTIVE'
        ORDER BY e.employee_id ASC
    """
    return query_db(sql, (target_date,))

def mark_single_attendance(emp_id, target_date, status, overtime_hours=0.0, notes=''):
    """Insert or update attendance for an employee on a specific date."""
    # Check if existing record
    existing = query_db(
        "SELECT attendance_id FROM attendance WHERE employee_id = ? AND date = ?",
        (emp_id, target_date),
        one=True
    )
    if existing:
        sql = """
            UPDATE attendance
            SET status = ?, overtime_hours = ?, notes = ?
            WHERE employee_id = ? AND date = ?
        """
        execute_db(sql, (status, overtime_hours, notes, emp_id, target_date))
    else:
        sql = """
            INSERT INTO attendance (employee_id, date, status, overtime_hours, notes)
            VALUES (?, ?, ?, ?, ?)
        """
        execute_db(sql, (emp_id, target_date, status, overtime_hours, notes))

def bulk_mark_attendance(records):
    """
    Mark attendance for multiple employees.
    records: list of tuples (emp_id, target_date, status, overtime_hours, notes)
    """
    for rec in records:
        mark_single_attendance(rec['employee_id'], rec['date'], rec['status'], rec.get('overtime_hours', 0.0), rec.get('notes', ''))

def get_employee_attendance_history(emp_id, start_date=None, end_date=None):
    """Retrieve date-wise attendance records for an employee."""
    sql = "SELECT * FROM attendance WHERE employee_id = ?"
    params = [emp_id]
    if start_date and end_date:
        sql += " AND date BETWEEN ? AND ?"
        params.extend([start_date, end_date])
    sql += " ORDER BY date DESC"
    return query_db(sql, tuple(params))

def get_attendance_summary_for_period(emp_id, start_date, end_date):
    """
    Compute total days present, unpaid leaves, half days, paid leaves, and total overtime hours
    for an employee between start_date and end_date.
    
    Business Rules:
    - PRESENT: 1.0 day worked
    - HALF_DAY: 0.5 day worked, 0.5 unpaid (or partial)
    - PAID_LEAVE: 1.0 day paid (0 deduction)
    - UNPAID_LEAVE or ABSENT: 1.0 day deduction
    """
    records = get_employee_attendance_history(emp_id, start_date, end_date)
    
    present_count = 0.0
    unpaid_leave_count = 0.0
    paid_leave_count = 0.0
    total_overtime = 0.0
    
    for r in records:
        st = r['status']
        ot = float(r['overtime_hours'] or 0.0)
        total_overtime += ot
        
        if st == 'PRESENT':
            present_count += 1.0
        elif st == 'HALF_DAY':
            present_count += 0.5
            unpaid_leave_count += 0.5
        elif st == 'PAID_LEAVE':
            paid_leave_count += 1.0
        elif st in ('UNPAID_LEAVE', 'ABSENT'):
            unpaid_leave_count += 1.0
            
    return {
        'total_records': len(records),
        'days_present': present_count,
        'unpaid_leave_days': unpaid_leave_count,
        'paid_leave_days': paid_leave_count,
        'total_overtime_hours': total_overtime
    }
