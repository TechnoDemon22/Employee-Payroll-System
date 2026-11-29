import os
import sqlite3
from flask import g, has_app_context
from config import Config

def dict_factory(cursor, row):
    """Convert SQLite row tuples to standard Python dictionaries."""
    fields = [column[0] for column in cursor.description]
    return {key: value for key, value in zip(fields, row)}

def connect_db():
    """Create a raw database connection based on Config."""
    if Config.USE_MYSQL:
        try:
            import pymysql
            import pymysql.cursors
            return pymysql.connect(
                host=Config.MYSQL_HOST,
                port=Config.MYSQL_PORT,
                user=Config.MYSQL_USER,
                password=Config.MYSQL_PASSWORD,
                database=Config.MYSQL_DB,
                cursorclass=pymysql.cursors.DictCursor,
                autocommit=True
            )
        except ImportError:
            raise ImportError("PyMySQL is not installed. Run 'pip install pymysql' to use MySQL.")
    else:
        conn = sqlite3.connect(Config.SQLITE_DB_PATH)
        conn.row_factory = dict_factory
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

def get_db():
    """Get active database connection for request context or standalone mode."""
    if has_app_context():
        if 'db' not in g:
            g.db = connect_db()
        return g.db
    return connect_db()

def close_db(e=None):
    """Close database connection at end of request context."""
    if has_app_context():
        db = g.pop('db', None)
        if db is not None:
            db.close()

def to_driver_sql(query):
    """
    Queries in this project use ? placeholders (SQLite style).
    PyMySQL expects %s instead, so convert them when MySQL is switched on.
    """
    return query.replace('?', '%s') if Config.USE_MYSQL else query

def query_db(query, args=(), one=False):
    """Helper to execute SELECT queries and fetch results as dicts."""
    db = get_db()
    cursor = db.cursor()
    cursor.execute(to_driver_sql(query), args)
    rv = cursor.fetchall()
    cursor.close()
    if not has_app_context():
        db.close()  # used outside a web request (tests, scripts): close right away
    return (rv[0] if rv else None) if one else rv

def execute_db(query, args=(), commit=True):
    """Helper to execute INSERT, UPDATE, DELETE queries and return lastrowid / affected rows."""
    db = get_db()
    cursor = db.cursor()
    cursor.execute(to_driver_sql(query), args)
    last_id = cursor.lastrowid
    if commit and not Config.USE_MYSQL:
        db.commit()
    cursor.close()
    if not has_app_context():
        db.close()  # used outside a web request (tests, scripts): close right away
    return last_id

def read_sql_statements(path):
    """Split a .sql file into single statements (for MySQL, which runs one at a time)."""
    with open(path, 'r', encoding='utf-8') as f:
        lines = [line for line in f if not line.strip().startswith('--')]
    return [stmt.strip() for stmt in ''.join(lines).split(';') if stmt.strip()]

def init_db(seed=True):
    """Create all tables (dropping old ones) and optionally load sample_data.sql."""
    print("Initializing Database...")
    sample_data_path = os.path.join(Config.BASE_DIR, 'sample_data.sql')
    if not Config.USE_MYSQL:
        # SQLite initialization
        conn = sqlite3.connect(Config.SQLITE_DB_PATH)
        conn.row_factory = dict_factory
        conn.execute("PRAGMA foreign_keys = ON;")
        
        schema_path = os.path.join(Config.BASE_DIR, 'schema.sql')
        with open(schema_path, 'r', encoding='utf-8') as f:
            conn.executescript(f.read())
            
        if seed and os.path.exists(sample_data_path):
            with open(sample_data_path, 'r', encoding='utf-8') as f:
                conn.executescript(f.read())
        conn.commit()
        conn.close()
        print(f"[OK] SQLite database initialized successfully at: {Config.SQLITE_DB_PATH}")
    else:
        # MySQL initialization: create the database if needed, then run the scripts
        import pymysql
        conn = pymysql.connect(
            host=Config.MYSQL_HOST, port=Config.MYSQL_PORT,
            user=Config.MYSQL_USER, password=Config.MYSQL_PASSWORD,
            charset='utf8mb4', autocommit=True
        )
        with conn.cursor() as cursor:
            cursor.execute(f"CREATE DATABASE IF NOT EXISTS `{Config.MYSQL_DB}` CHARACTER SET utf8mb4")
            cursor.execute(f"USE `{Config.MYSQL_DB}`")
            scripts = [os.path.join(Config.BASE_DIR, 'schema_mysql.sql')]
            if seed:
                scripts.append(sample_data_path)
            for path in scripts:
                for statement in read_sql_statements(path):
                    cursor.execute(statement)
        conn.close()
        print(f"[OK] MySQL database '{Config.MYSQL_DB}' initialized on {Config.MYSQL_HOST}:{Config.MYSQL_PORT}")

def database_exists():
    """True if the tables are already there (SQLite file exists / MySQL has the employees table)."""
    if not Config.USE_MYSQL:
        return os.path.exists(Config.SQLITE_DB_PATH)
    import pymysql
    try:
        conn = connect_db()
    except pymysql.err.OperationalError:
        return False  # database not created yet (or server unreachable: init_db will show the error)
    with conn.cursor() as cursor:
        cursor.execute("SHOW TABLES LIKE 'employees'")
        found = cursor.fetchone() is not None
    conn.close()
    return found

def database_is_outdated():
    """True if payroll.db was made by an older version of this app (before PF/TDS percentages)."""
    if Config.USE_MYSQL:
        return False
    conn = sqlite3.connect(Config.SQLITE_DB_PATH)
    columns = [row[1] for row in conn.execute("PRAGMA table_info(deductions)")]
    conn.close()
    return 'percent_of' not in columns

def prepare_database():
    """
    Called when the app starts. Creates the database on the first run. If payroll.db
    was made by an older version, it is kept as payroll-old.db and a new one is created.
    """
    if not database_exists():
        init_db(seed=True)
    elif database_is_outdated():
        old_copy = os.path.splitext(Config.SQLITE_DB_PATH)[0] + '-old.db'
        os.replace(Config.SQLITE_DB_PATH, old_copy)
        print(f"[INFO] payroll.db was made by an older version of this app; kept it as {old_copy}")
        init_db(seed=True)

if __name__ == '__main__':
    # Running "python database.py" resets everything to the sample data
    init_db(seed=True)
