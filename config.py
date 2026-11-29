import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

class Config:
    """Application configuration parameters."""
    BASE_DIR = BASE_DIR
    SECRET_KEY = os.environ.get('SECRET_KEY', 'payroll-secret-key-student-mini-project-2026')
    
    # Toggle USE_MYSQL to True if running on a local MySQL / XAMPP server
    USE_MYSQL = False
    
    # SQLite Database Configuration (Default: Zero setup, works out of the box)
    SQLITE_DB_PATH = os.path.join(BASE_DIR, 'payroll.db')
    
    # MySQL Database Configuration (Optional: for MySQL lab viva or submission)
    MYSQL_HOST = os.environ.get('MYSQL_HOST', 'localhost')
    MYSQL_PORT = int(os.environ.get('MYSQL_PORT', 3306))
    MYSQL_USER = os.environ.get('MYSQL_USER', 'root')
    MYSQL_PASSWORD = os.environ.get('MYSQL_PASSWORD', '')
    MYSQL_DB = os.environ.get('MYSQL_DB', 'employee_payroll_db')
    
    # Core Business Logic Rules
    STANDARD_WORKING_DAYS = 30  # Standard monthly denominator for proration
    OVERTIME_MULTIPLIER = 1.5   # 1.5x regular hourly overtime rate
    COMPANY_NAME = "Apex Infotech Solutions Pvt. Ltd."
    COMPANY_ADDRESS = "Plot 42, Tech Park Central, Bangalore, Karnataka - 560100"
    COMPANY_EMAIL = "payroll@example.com"
