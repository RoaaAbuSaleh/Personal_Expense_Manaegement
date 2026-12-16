# crud_sample.py - FR-3 (Create) and FR-4 (Update / Delete) for transactions
import math
from datetime import datetime

from src import db


# ---------- small checks (NFR-4) ----------
def check_amount(amount):
    """Returns (number, None) if fine, or (None, error message)."""
    if amount is None or str(amount).strip() == "":
        return None, "Amount is required."
    try:
        number = float(amount)
    except ValueError:
        return None, "Amount must be a number."
    if not math.isfinite(number):
        return None, "Amount must be a number."
    if number <= 0:
        return None, "Amount must be greater than zero."
    if round(number, 2) != number:
        return None, "Amount can have 2 decimals at most."
    return number, None


def check_date(date):
    """The date must be real and written like 2026-11-20."""
    if not isinstance(date, str) or len(date) != 10:
        return "Date must be like 2026-11-20."
    try:
        datetime.strptime(date, "%Y-%m-%d")
    except ValueError:
        return "This date does not exist."
    return None


def month_is_over_cap(conn, id_user, date):
    """True if the expenses of that month are more than the budget cap."""
    year = int(date[:4])
    month = int(date[5:7])
    budget = conn.execute("SELECT budget_cap FROM Budgets WHERE id_user = ? AND month = ? AND year = ?",
                          (id_user, month, year)).fetchone()
    if budget is None:
        return False
    spent = conn.execute("""SELECT COALESCE(SUM(t.amount), 0) FROM Transactions t
                            JOIN Categories c ON c.id_category = t.id_category
                            WHERE t.id_user = ? AND c.type = 'Expense'
                            AND substr(t.date_transaction, 1, 7) = ?""", (id_user, date[:7])).fetchone()[0]
    return spent > budget["budget_cap"]


# ---------- READ one ----------
def get_transaction(id_user, id_transaction):
    conn = db.get_connection()
    row = conn.execute("""SELECT t.*, c.type AS type FROM Transactions t
                          JOIN Categories c ON c.id_category = t.id_category
                          WHERE t.id_transaction = ? AND t.id_user = ?""",
                       (id_transaction, id_user)).fetchone()
    conn.close()
    return dict(row) if row else None


# ---------- CREATE ----------
def add_transaction(id_user, id_category, amount, date, note=""):
    number, error = check_amount(amount)
    if error:
        return db.fail(error)
    error = check_date(date)
    if error:
        return db.fail(error)
    if note and len(note) > 255:
        return db.fail("Note is too long.")

    conn = db.get_connection()
    category = conn.execute("SELECT * FROM Categories WHERE id_category = ?", (id_category,)).fetchone()
    if category is None:
        conn.close()
        return db.fail("Please choose a category.")

    cur = conn.execute("""INSERT INTO Transactions (id_user, id_category, amount, date_transaction, note)
                          VALUES (?, ?, ?, ?, ?)""", (id_user, id_category, number, date, note or ""))
    conn.commit()
    new_id = cur.lastrowid

    over = category["type"] == "Expense" and month_is_over_cap(conn, id_user, date)
    conn.close()
    result = db.ok("Transaction saved successfully.", id_transaction=new_id, budget_exceeded=over)
    if over:
        result["warning"] = "Monthly budget exceeded!"
    return result


# ---------- UPDATE ----------
def update_transaction(id_user, id_transaction, amount=None, id_category=None, date=None, note=None):
    """Only the values you send are changed. A user can only edit his own transactions."""
    old = get_transaction(id_user, id_transaction)
    if old is None:
        return db.fail("Transaction not found.")

    if amount is not None:
        number, error = check_amount(amount)
        if error:
            return db.fail(error)
    else:
        number = old["amount"]

    if date is not None:
        error = check_date(date)
        if error:
            return db.fail(error)
    else:
        date = old["date_transaction"]

    if note is not None and len(note) > 255:
        return db.fail("Note is too long.")
    if note is None:
        note = old["note"]
    if id_category is None:
        id_category = old["id_category"]

    conn = db.get_connection()
    category = conn.execute("SELECT * FROM Categories WHERE id_category = ?", (id_category,)).fetchone()
    if category is None:
        conn.close()
        return db.fail("Category does not exist.")
    if category["type"] != old["type"]:
        conn.close()
        return db.fail("You cannot change Income to Expense or the opposite.")

    conn.execute("""UPDATE Transactions SET id_category = ?, amount = ?, date_transaction = ?, note = ?
                    WHERE id_transaction = ?""", (id_category, number, date, note, id_transaction))
    conn.commit()
    over = category["type"] == "Expense" and month_is_over_cap(conn, id_user, date)
    conn.close()
    return db.ok("Transaction updated successfully.", budget_exceeded=over)


# ---------- DELETE ----------
def delete_transaction(id_user, id_transaction):
    if get_transaction(id_user, id_transaction) is None:
        return db.fail("Transaction not found.")
    conn = db.get_connection()
    conn.execute("DELETE FROM Transactions WHERE id_transaction = ?", (id_transaction,))
    conn.commit()
    conn.close()
    return db.ok("Transaction deleted.")
