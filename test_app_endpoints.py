import unittest
from app import app
from database import init_db

class FlaskAppEndToEndTestCase(unittest.TestCase):
    def setUp(self):
        app.config['TESTING'] = True
        app.config['WTF_CSRF_ENABLED'] = False
        self.client = app.test_client()
        # Ensure fresh DB
        init_db(seed=True)

    def test_01_login_flow(self):
        # GET Login page
        res = self.client.get('/login')
        self.assertEqual(res.status_code, 200)
        self.assertIn(b'Employee Payroll System', res.data)

        # POST invalid login
        res = self.client.post('/login', data={'username': 'admin', 'password': 'wrongpassword'})
        self.assertEqual(res.status_code, 200)
        self.assertIn(b'Invalid username or password', res.data)

        # POST valid login
        res = self.client.post('/login', data={'username': 'admin', 'password': 'admin123'}, follow_redirects=True)
        self.assertEqual(res.status_code, 200)
        self.assertIn(b'Welcome back, admin', res.data)
        self.assertIn(b'System Overview', res.data)

    def test_02_authenticated_pages(self):
        # Sign in
        self.client.post('/login', data={'username': 'admin', 'password': 'admin123'})

        # Dashboard
        res = self.client.get('/dashboard')
        self.assertEqual(res.status_code, 200)
        self.assertIn(b'Active Employees', res.data)

        # Employees list
        res = self.client.get('/employees')
        self.assertEqual(res.status_code, 200)
        self.assertIn(b'Rahul Sharma', res.data)
        self.assertIn(b'Priya Patel', res.data)

        # Attendance roster
        res = self.client.get('/attendance?date=2026-09-01')
        self.assertEqual(res.status_code, 200)
        self.assertIn(b'Shift Attendance for 2026-09-01', res.data)

        # Run Payroll page
        res = self.client.get('/payroll/run')
        self.assertEqual(res.status_code, 200)
        self.assertIn(b'Payroll Processing Engine', res.data)

        # Run payroll for September
        res = self.client.post('/payroll/run', data={
            'period_start': '2026-09-01',
            'period_end': '2026-09-30',
            'dept_id': 'ALL'
        }, follow_redirects=True)
        self.assertEqual(res.status_code, 200)
        self.assertIn(b'Monthly Payroll Register', res.data)

        # View Payslip for Employee 1
        res = self.client.get('/payroll/payslip/1')
        self.assertEqual(res.status_code, 200)
        self.assertIn(b'PAYSLIP', res.data)
        self.assertIn(b'Rahul Sharma', res.data)
        self.assertIn(b'Apex Infotech Solutions', res.data)

        # Reports page
        res = self.client.get('/reports')
        self.assertEqual(res.status_code, 200)
        self.assertIn(b'Department-Wise Salary Expense Summary', res.data)
        self.assertIn(b'Annual Employee Compensation Summary', res.data)

    def test_03_role_based_access(self):
        # HR user cannot delete employees
        self.client.post('/login', data={'username': 'hr_manager', 'password': 'hr123'})
        res = self.client.post('/employees/delete/6', follow_redirects=True)
        self.assertIn(b'Administrator privileges required', res.data)

if __name__ == '__main__':
    unittest.main()
