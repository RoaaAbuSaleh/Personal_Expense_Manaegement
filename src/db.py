# db.py - connection to the SQLite database (Tier-3 helper)
import os
import sqlite3

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "database", "moneywise.db")
SCHEMA_PATH = os.path.join(BASE_DIR, "database", "schema.sql")


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row          # lets us write row["amount"]
    conn.execute("PRAGMA foreign_keys = ON")  # without this SQLite ignores foreign keys
    return conn


def create_database():
    """Build the tables from schema.sql if the database file is new."""
    conn = sqlite3.connect(DB_PATH)
    table = conn.execute("SELECT name FROM sqlite_master WHERE name = 'Users'").fetchone()
    if table is None:
        conn.execute("PRAGMA foreign_keys = OFF")   # schema.sql inserts Budgets before Users
        with open(SCHEMA_PATH, encoding="utf-8") as f:
            conn.executescript(f.read())
    conn.close()


def fail(message):
    return {"success": False, "message": message}


def ok(message, **extra):
    result = {"success": True, "message": message}
    result.update(extra)
    return result
