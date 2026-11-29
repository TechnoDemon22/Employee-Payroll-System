import unittest
import sqlite3
from database import init_db
from models.payroll import calculate_employee_payroll, process_payroll_for_period, get_payslip_detail
from models.employee import get_employee_by_id

class PayrollEngineTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Initialize fresh DB with sample data
        init_db(seed=True)

    def test_01_full_attendance_payroll(self):
        """Test calculation for employee with full attendance (Rahul Sharma, ID 1)"""
        # Rahul: Base 75000, 6 hrs OT, allowances = 22500, deductions = 15200
        # OT rate = 400 * 1.5 = 600/hr. 6 hrs OT = 3600
        # Gross = 75000 + 3600 + 22500 = 101100
        # Net = 101100 - 15200 = 85900
        res = calculate_employee_payroll(1, '2026-09-01', '2026-09-30')
        self.assertEqual(res['base_salary'], 75000.00)
        self.assertEqual(res['overtime_hours'], 6.0)
        self.assertEqual(res['overtime_pay'], 3600.00)
        self.assertEqual(res['total_allowances'], 22500.00)
        self.assertEqual(res['gross_pay'], 101100.00)
        self.assertEqual(res['total_deductions'], 15200.00)
        self.assertEqual(res['net_pay'], 85900.00)

    def test_02_leave_deduction_payroll(self):
        """Test calculation for employee with unpaid leave and half-day (Priya Patel, ID 2)"""
        # Priya: Base 45000, 1 unpaid leave (1 day) + 1 half day (0.5 day) = 1.5 unpaid leave days in September sample
        # Daily rate = 45000 / 30 = 1500
        # Leave deduction = 1.5 * 1500 = 2250
        # Base earned = 45000 - 2250 = 42750
        # OT: 3 hrs @ (250 * 1.5) = 1125
        # Allowances: 11700
        # Gross = 42750 + 1125 + 11700 = 55575.00
        # Deductions = 7300
        # Net = 55575 - 7300 = 48275.00
        res = calculate_employee_payroll(2, '2026-09-01', '2026-09-30')
        self.assertEqual(res['unpaid_leave_days'], 1.5)
        self.assertEqual(res['daily_rate'], 1500.00)
        self.assertEqual(res['leave_deduction'], 2250.00)
        self.assertEqual(res['overtime_pay'], 1125.00)
        self.assertEqual(res['total_allowances'], 11700.00)
        self.assertEqual(res['gross_pay'], 55575.00)
        self.assertEqual(res['total_deductions'], 7300.00)
        self.assertEqual(res['net_pay'], 48275.00)

    def test_03_run_payroll_processing(self):
        """Test running batch payroll for all employees in September 2026"""
        count = process_payroll_for_period('2026-09-01', '2026-09-30')
        self.assertEqual(count, 6)
        
        # Verify payslip retrieval for processed employee 1
        slip = get_payslip_detail(1)
        self.assertIsNotNone(slip)
        self.assertEqual(slip['payroll']['first_name'], 'Rahul')
        self.assertTrue(len(slip['earnings']) > 0)
        self.assertTrue(len(slip['deductions']) > 0)

if __name__ == '__main__':
    unittest.main()
