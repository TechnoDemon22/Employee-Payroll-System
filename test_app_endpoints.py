import os
import tempfile
import unittest

from config import Config

# Run the tests on a throwaway SQLite file so your real payroll.db is never reset
Config.USE_MYSQL = False
Config.SQLITE_DB_PATH = os.path.join(tempfile.mkdtemp(), 'test_app.db')

from app import app
from database import init_db, query_db

SEPT = {'period_start': '2026-09-01', 'period_end': '2026-09-30', 'dept_id': 'ALL'}


class FlaskAppEndToEndTestCase(unittest.TestCase):
    def setUp(self):
        app.config['TESTING'] = True
        self.client = app.test_client()
        # Fresh sample data for every test
        init_db(seed=True)

    def login(self, username, password):
        return self.client.post('/login', data={'username': username, 'password': password})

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
        self.login('admin', 'admin123')

        res = self.client.get('/dashboard')
        self.assertEqual(res.status_code, 200)
        self.assertIn(b'Active Employees', res.data)

        res = self.client.get('/employees')
        self.assertEqual(res.status_code, 200)
        self.assertIn(b'Rahul Sharma', res.data)
        self.assertIn(b'Priya Patel', res.data)

        res = self.client.get('/attendance?date=2026-09-01')
        self.assertEqual(res.status_code, 200)
        self.assertIn(b'Shift Attendance for 2026-09-01', res.data)

        res = self.client.get('/employees/1/allowances-deductions')
        self.assertEqual(res.status_code, 200)
        self.assertIn('% of basic'.encode(), res.data)
        self.assertIn('% of gross'.encode(), res.data)

        res = self.client.get('/payroll/run')
        self.assertEqual(res.status_code, 200)
        self.assertIn(b'Payroll Processing Engine', res.data)

        res = self.client.post('/payroll/run', data=SEPT, follow_redirects=True)
        self.assertEqual(res.status_code, 200)
        self.assertIn(b'Monthly Payroll Register', res.data)
        self.assertIn(b'pending until an admin marks them paid', res.data)

        # August sample payslip for Rahul Sharma
        res = self.client.get('/payroll/payslip/1')
        self.assertEqual(res.status_code, 200)
        self.assertIn(b'PAYSLIP', res.data)
        self.assertIn(b'Rahul Sharma', res.data)
        self.assertIn(b'Apex Infotech Solutions', res.data)
        self.assertIn(b'Provident Fund (PF) @ 12% of basic', res.data)

        res = self.client.get('/reports')
        self.assertEqual(res.status_code, 200)
        self.assertIn(b'Department-Wise Salary Expense Summary', res.data)
        self.assertIn(b'Annual Employee Compensation Summary', res.data)

    def test_03_role_based_access(self):
        self.login('hr_manager', 'hr123')
        # HR user cannot delete employees
        res = self.client.post('/employees/delete/6', follow_redirects=True)
        self.assertIn(b'Administrator privileges required', res.data)
        # HR can run payroll but cannot approve payment
        self.client.post('/payroll/run', data=SEPT)
        res = self.client.post('/payroll/mark-all-paid', follow_redirects=True)
        self.assertIn(b'Administrator privileges required', res.data)
        pending = query_db("SELECT COUNT(*) as cnt FROM payroll WHERE payment_status = 'PENDING'", one=True)['cnt']
        self.assertEqual(pending, 6)

    def test_04_admin_approves_pay(self):
        self.login('admin', 'admin123')
        self.client.post('/payroll/run', data=SEPT)
        res = self.client.get('/dashboard')
        self.assertIn(b'Salaries Awaiting Approval', res.data)

        payroll_id = query_db(
            "SELECT payroll_id FROM payroll WHERE employee_id = 1 AND period_start = '2026-09-01'", one=True
        )['payroll_id']
        res = self.client.post(f'/payroll/{payroll_id}/mark-paid',
                               data={'next': f'/payroll/payslip/{payroll_id}'}, follow_redirects=True)
        self.assertIn(b'approved and marked as paid', res.data)
        self.assertIn(b'Paid to the registered bank account', res.data)

        res = self.client.post('/payroll/mark-all-paid', follow_redirects=True)
        self.assertIn(b'5 pending salary record(s) approved', res.data)

    def test_05_paid_employee_cannot_be_deleted(self):
        self.login('admin', 'admin123')
        # Rahul has a paid August payslip, so his record is kept
        res = self.client.post('/employees/delete/1', follow_redirects=True)
        self.assertIn(b'set the status to Terminated instead', res.data)
        self.assertIsNotNone(query_db("SELECT employee_id FROM employees WHERE employee_id = 1", one=True))
        # Vikram has no payroll yet, so he can be deleted
        res = self.client.post('/employees/delete/5', follow_redirects=True)
        self.assertIn(b'removed from database', res.data)

    def test_06_pay_config_validation(self):
        self.login('admin', 'admin123')
        form = {'allowance_1': 12000, 'allowance_2': 6000, 'allowance_3': 2500, 'allowance_4': 2000,
                'deduction_1': 12, 'deduction_2': 7.5, 'deduction_3': 1500, 'deduction_4': 200}

        res = self.client.post('/employees/1/allowances-deductions',
                               data={**form, 'deduction_3': -50}, follow_redirects=True)
        self.assertIn(b'Nothing was saved', res.data)

        res = self.client.post('/employees/1/allowances-deductions',
                               data={**form, 'deduction_1': 120}, follow_redirects=True)
        self.assertIn(b'a percentage cannot be more than 100', res.data)

        res = self.client.post('/employees/1/allowances-deductions',
                               data={**form, 'deduction_2': 10}, follow_redirects=True)
        self.assertIn(b'saved for Rahul Sharma', res.data)
        tds = query_db("SELECT custom_amount FROM employee_deductions WHERE employee_id = 1 AND deduction_id = 2",
                       one=True)['custom_amount']
        self.assertEqual(float(tds), 10.0)

    def test_07_login_redirect_stays_on_site(self):
        res = self.client.get('/employees')
        self.assertIn('/login?next=/employees', res.headers['Location'].replace('%2F', '/'))

        res = self.client.post('/login?next=/employees', data={'username': 'admin', 'password': 'admin123'})
        self.assertTrue(res.headers['Location'].endswith('/employees'))

        for evil in ('//evil.example', 'https://evil.example', '/\\evil.example', '/\t/evil.example'):
            self.client.get('/logout')
            res = self.client.post('/login', query_string={'next': evil},
                                   data={'username': 'admin', 'password': 'admin123'})
            self.assertTrue(res.headers['Location'].endswith('/dashboard'), evil)

    def test_08_debug_mode_off_by_default(self):
        if os.environ.get('FLASK_DEBUG') != '1':
            self.assertFalse(app.debug)


if __name__ == '__main__':
    unittest.main()
