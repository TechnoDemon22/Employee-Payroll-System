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

def query_db(query, args=(), one=False):
    """Helper to execute SELECT queries and fetch results as dicts."""
    db = get_db()
    cursor = db.cursor()
    cursor.execute(query, args)
    rv = cursor.fetchall()
    cursor.close()
    return (rv[0] if rv else None) if one else rv

def execute_db(query, args=(), commit=True):
    """Helper to execute INSERT, UPDATE, DELETE queries and return lastrowid / affected rows."""
    db = get_db()
    cursor = db.cursor()
    cursor.execute(query, args)
    last_id = cursor.lastrowid
    if commit and not Config.USE_MYSQL:
        db.commit()
    cursor.close()
    return last_id

def init_db(seed=True):
    """Initialize database tables using schema.sql and optionally seed with sample_data.sql."""
    print("Initializing Database...")
    if not Config.USE_MYSQL:
        # SQLite initialization
        conn = sqlite3.connect(Config.SQLITE_DB_PATH)
        conn.row_factory = dict_factory
        conn.execute("PRAGMA foreign_keys = ON;")
        
        schema_path = os.path.join(Config.BASE_DIR, 'schema.sql')
        with open(schema_path, 'r', encoding='utf-8') as f:
            conn.executescript(f.read())
            
        if seed:
            sample_data_path = os.path.join(Config.BASE_DIR, 'sample_data.sql')
            if os.path.exists(sample_data_path):
                with open(sample_data_path, 'r', encoding='utf-8') as f:
                    conn.executescript(f.read())
        conn.commit()
        conn.close()
        print(f"[OK] SQLite database initialized successfully at: {Config.SQLITE_DB_PATH}")
    else:
        print("[INFO] Please run schema.sql and sample_data.sql directly in your MySQL client / phpMyAdmin.")

if __name__ == '__main__':
    init_db(seed=True)
