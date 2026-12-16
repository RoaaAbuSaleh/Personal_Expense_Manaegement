# search_sample.py - FR-2: Browse and search (READ)
from datetime import datetime

from src import db


def get_categories():
    """READ all categories (used for the dropdown lists)."""
    conn = db.get_connection()
    rows = conn.execute("SELECT * FROM Categories ORDER BY id_category").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def search_transactions(id_user, month=None, id_category=None, tx_type=None):
    """READ the transactions of ONE user. The filters are optional.
    month looks like 2026-11, tx_type is Income or Expense."""
    if month:
        try:
            datetime.strptime(month, "%Y-%m")
        except ValueError:
            return db.fail("Month must be like 2026-11.")
    if tx_type and tx_type not in ("Income", "Expense"):
        return db.fail("Type must be Income or Expense.")

    sql = """SELECT t.id_transaction, t.id_category, c.name_category AS category, c.type AS type,
                    t.amount, t.date_transaction AS date, t.note
             FROM Transactions t JOIN Categories c ON c.id_category = t.id_category
             WHERE t.id_user = ?"""
    values = [id_user]
    if month:
        sql += " AND substr(t.date_transaction, 1, 7) = ?"
        values.append(month)
    if id_category:
        sql += " AND t.id_category = ?"
        values.append(id_category)
    if tx_type:
        sql += " AND c.type = ?"
        values.append(tx_type)
    sql += " ORDER BY t.date_transaction DESC"

    conn = db.get_connection()
    rows = [dict(r) for r in conn.execute(sql, values).fetchall()]
    conn.close()

    total_income = 0
    total_expense = 0
    for r in rows:
        if r["type"] == "Income":
            total_income += r["amount"]
        else:
            total_expense += r["amount"]

    return db.ok("Found %d transactions." % len(rows), transactions=rows,
                 total_income=round(total_income, 2), total_expense=round(total_expense, 2))
