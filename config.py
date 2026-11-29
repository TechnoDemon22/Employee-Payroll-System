import os
import secrets

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

class Config:
    """Application configuration parameters."""
    BASE_DIR = BASE_DIR
    # Signs the login cookie. Set SECRET_KEY in the environment to keep people
    # signed in across restarts; otherwise a new random key is made at each start.
    SECRET_KEY = os.environ.get('SECRET_KEY') or secrets.token_hex(32)

    # Flask debug mode shows code and a console on errors, so it stays off
    # unless you start the app with FLASK_DEBUG=1 on your own machine.
    DEBUG = os.environ.get('FLASK_DEBUG') == '1'

    # Set USE_MYSQL to True to use a local MySQL / XAMPP (MariaDB) server instead of SQLite.
    # Then run "python database.py" once to create the tables and sample data.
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
