import os
import tempfile
import unittest

from config import Config

# Run the tests on a throwaway SQLite file so your real payroll.db is never reset
Config.USE_MYSQL = False
Config.SQLITE_DB_PATH = os.path.join(tempfile.mkdtemp(), 'test_payroll.db')

import sqlite3
from database import init_db, query_db, prepare_database
from models.payroll import (
    calculate_employee_payroll, process_payroll_for_period, get_payslip_detail,
    mark_payroll_paid, mark_all_pending_paid
)
from models.employee import create_employee
from models.allowance_deduction import update_employee_deduction

SEPT = ('2026-09-01', '2026-09-30')


class PayrollEngineTestCase(unittest.TestCase):
    def setUp(self):
        # Fresh sample data for every test
        init_db(seed=True)

    def test_01_full_attendance_payroll(self):
        """Rahul Sharma (ID 1): full attendance, 6 hrs overtime"""
        # OT = 6 hrs x 400 x 1.5 = 3600, Allowances = 22500
        # Gross = 75000 + 3600 + 22500 = 101100
        # PF = 12% of 75000 = 9000, TDS = 7.5% of 101100 = 7582.50
        # Deductions = 9000 + 7582.50 + 1500 (health) + 200 (PT) = 18282.50
        # Net = 101100 - 18282.50 = 82817.50
        res = calculate_employee_payroll(1, *SEPT)
        self.assertEqual(res['base_salary'], 75000.00)
        self.assertEqual(res['overtime_hours'], 6.0)
        self.assertEqual(res['overtime_pay'], 3600.00)
        self.assertEqual(res['total_allowances'], 22500.00)
        self.assertEqual(res['gross_pay'], 101100.00)
        self.assertEqual(res['total_deductions'], 18282.50)
        self.assertEqual(res['net_pay'], 82817.50)

    def test_02_leave_deduction_payroll(self):
        """Priya Patel (ID 2): 1 unpaid leave + 1 half day = 1.5 unpaid days"""
        # Daily rate = 45000 / 30 = 1500, Leave deduction = 1.5 x 1500 = 2250
        # Basic earned = 45000 - 2250 = 42750, OT = 3 hrs x 250 x 1.5 = 1125
        # Gross = 42750 + 1125 + 11700 = 55575
        # PF = 12% of 42750 = 5130 (PF follows the basic actually earned)
        # TDS = 4% of 55575 = 2223
        # Deductions = 5130 + 2223 + 1000 + 200 = 8553, Net = 55575 - 8553 = 47022
        res = calculate_employee_payroll(2, *SEPT)
        self.assertEqual(res['unpaid_leave_days'], 1.5)
        self.assertEqual(res['daily_rate'], 1500.00)
        self.assertEqual(res['leave_deduction'], 2250.00)
        self.assertEqual(res['earned_base'], 42750.00)
        self.assertEqual(res['overtime_pay'], 1125.00)
        self.assertEqual(res['gross_pay'], 55575.00)
        self.assertEqual(res['total_deductions'], 8553.00)
        self.assertEqual(res['net_pay'], 47022.00)

    def test_03_deduction_lines_show_rates(self):
        """Each percentage deduction says what it was calculated on"""
        res = calculate_employee_payroll(1, *SEPT)
        lines = {d['name']: d['amount'] for d in res['itemized_deductions']}
        self.assertEqual(lines['Provident Fund (PF) @ 12% of basic'], 9000.00)
        self.assertEqual(lines['Income Tax (TDS) @ 7.5% of gross'], 7582.50)
        self.assertEqual(lines['Professional Tax (PT)'], 200.00)
        self.assertEqual(round(sum(lines.values()), 2), res['total_deductions'])

    def test_04_new_employee_gets_default_rates(self):
        """A new employee starts with PF 12% of basic and TDS 5% of gross"""
        emp_id = create_employee('Test', 'User', 'test.user@example.com', '', '2026-09-01', 1, 1)
        # Junior SWE: basic 45000, default allowances 8000 + 5000 + 2000 + 1500 = 16500
        # Gross = 61500, PF = 5400, TDS = 3075, Health 1200, PT 200 -> 9875, Net = 51625
        res = calculate_employee_payroll(emp_id, *SEPT)
        self.assertEqual(res['gross_pay'], 61500.00)
        self.assertEqual(res['total_deductions'], 9875.00)
        self.assertEqual(res['net_pay'], 51625.00)

    def test_05_custom_tds_rate(self):
        """Changing one employee's TDS rate changes only their tax"""
        update_employee_deduction(3, 2, 10)  # Amit Verma: TDS 10% of gross
        # Gross = 40000 + 10000 = 50000, TDS = 5000, PF = 4800, Health 1000, PT 200
        res = calculate_employee_payroll(3, *SEPT)
        self.assertEqual(res['total_deductions'], 11000.00)
        self.assertEqual(res['net_pay'], 39000.00)

    def test_06_run_creates_pending_records(self):
        """A payroll run saves salaries as PENDING, not PAID"""
        processed, skipped = process_payroll_for_period(*SEPT)
        self.assertEqual((processed, skipped), (6, 0))
        rows = query_db("SELECT payment_status FROM payroll WHERE period_start = ?", (SEPT[0],))
        self.assertEqual({r['payment_status'] for r in rows}, {'PENDING'})

    def test_07_paid_records_are_locked(self):
        """Once paid, running the period again never changes that salary"""
        process_payroll_for_period(*SEPT)
        rahul = query_db(
            "SELECT payroll_id, net_pay FROM payroll WHERE employee_id = 1 AND period_start = ?",
            (SEPT[0],), one=True
        )
        self.assertTrue(mark_payroll_paid(rahul['payroll_id']))
        self.assertFalse(mark_payroll_paid(rahul['payroll_id']))  # already paid

        update_employee_deduction(1, 2, 20)  # raise Rahul's TDS, then run again
        processed, skipped = process_payroll_for_period(*SEPT)
        self.assertEqual((processed, skipped), (5, 1))
        again = query_db("SELECT net_pay, payment_status FROM payroll WHERE payroll_id = ?",
                         (rahul['payroll_id'],), one=True)
        self.assertEqual(again['net_pay'], rahul['net_pay'])
        self.assertEqual(again['payment_status'], 'PAID')

    def test_08_mark_all_pending_paid(self):
        process_payroll_for_period(*SEPT)
        self.assertEqual(mark_all_pending_paid(), 6)
        self.assertEqual(mark_all_pending_paid(), 0)

    def test_09_payslip_columns_add_up(self):
        """On Priya's payslip, each column adds up to its total"""
        process_payroll_for_period(*SEPT)
        payroll_id = query_db(
            "SELECT payroll_id FROM payroll WHERE employee_id = 2 AND period_start = ?", (SEPT[0],), one=True
        )['payroll_id']
        slip = get_payslip_detail(payroll_id)
        p = slip['payroll']
        earned_basic = p['base_salary'] - p['leave_deduction']
        self.assertAlmostEqual(earned_basic + sum(i['amount'] for i in slip['earnings']), p['gross_pay'])
        self.assertAlmostEqual(sum(i['amount'] for i in slip['deductions']), p['total_deductions'])
        self.assertAlmostEqual(p['gross_pay'] - p['total_deductions'], p['net_pay'])

    def test_10_seeded_august_payslip_adds_up(self):
        """The paid August sample payslips follow the same formulas"""
        for payroll_id in (1, 2):
            p = get_payslip_detail(payroll_id)['payroll']
            self.assertEqual(p['payment_status'], 'PAID')
            self.assertAlmostEqual(p['gross_pay'] - p['total_deductions'], p['net_pay'])

    def test_11_outdated_database_is_replaced(self):
        """A payroll.db from before PF/TDS percentages is kept aside and recreated"""
        if Config.USE_MYSQL:
            self.skipTest("only applies to the SQLite file")
        old_path = Config.SQLITE_DB_PATH
        try:
            Config.SQLITE_DB_PATH = os.path.join(tempfile.mkdtemp(), 'payroll.db')
            conn = sqlite3.connect(Config.SQLITE_DB_PATH)
            conn.execute("CREATE TABLE deductions (deduction_id INTEGER PRIMARY KEY, name TEXT, "
                         "is_percentage INTEGER, default_value REAL)")
            conn.commit()
            conn.close()

            prepare_database()

            folder = os.path.dirname(Config.SQLITE_DB_PATH)
            self.assertTrue(os.path.exists(os.path.join(folder, 'payroll-old.db')))
            pf = query_db("SELECT is_percentage, percent_of, default_value FROM deductions WHERE deduction_id = 1",
                          one=True)
            self.assertEqual((pf['is_percentage'], pf['percent_of'], pf['default_value']), (1, 'BASIC', 12.0))
        finally:
            Config.SQLITE_DB_PATH = old_path


if __name__ == '__main__':
    unittest.main()
