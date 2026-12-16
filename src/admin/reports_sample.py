# reports_sample.py - FR-5: budget cap, savings report, and Admin management
from datetime import datetime

from src import db
from src.auth.login_sample import hash_password, is_admin

NO_ACCESS = "Access denied (403): Admin only."


# =============== budget and report (for User) ===============
def set_budget(id_user, month, budget_cap):
    """CREATE the cap of a month, or UPDATE it if it already exists. month = 2026-11"""
    try:
        d = datetime.strptime(month, "%Y-%m")
    except (ValueError, TypeError):
        return db.fail("Month must be like 2026-11.")
    try:
        cap = float(budget_cap)
    except (ValueError, TypeError):
        return db.fail("Budget cap must be a number.")
    if cap <= 0:
        return db.fail("Budget cap must be greater than zero.")

    conn = db.get_connection()
    old = conn.execute("SELECT id_budget FROM Budgets WHERE id_user = ? AND month = ? AND year = ?",
                       (id_user, d.month, d.year)).fetchone()
    if old:
        conn.execute("UPDATE Budgets SET budget_cap = ? WHERE id_budget = ?", (cap, old["id_budget"]))
    else:
        conn.execute("INSERT INTO Budgets (id_user, month, year, budget_cap) VALUES (?, ?, ?, ?)",
                     (id_user, d.month, d.year, cap))
    conn.commit()
    conn.close()
    return db.ok("Budget cap saved.")


def get_report(id_user, month):
    """READ the savings report of one month: income, expenses, saving, and the budget indicator."""
    try:
        d = datetime.strptime(month, "%Y-%m")
    except (ValueError, TypeError):
        return db.fail("Month must be like 2026-11.")

    conn = db.get_connection()
    rows = conn.execute("""SELECT c.type AS type, SUM(t.amount) AS total
                           FROM Transactions t JOIN Categories c ON c.id_category = t.id_category
                           WHERE t.id_user = ? AND substr(t.date_transaction, 1, 7) = ?
                           GROUP BY c.type""", (id_user, month)).fetchall()
    income = 0
    expense = 0
    for r in rows:
        if r["type"] == "Income":
            income = r["total"]
        else:
            expense = r["total"]
    budget = conn.execute("SELECT budget_cap FROM Budgets WHERE id_user = ? AND month = ? AND year = ?",
                          (id_user, d.month, d.year)).fetchone()
    conn.close()

    cap = budget["budget_cap"] if budget else None
    percent = 0
    over = False
    if cap:
        percent = round(expense / cap * 100, 1)
        over = expense > cap          # the frontend makes the bar red when this is True

    return db.ok("Report ready.", month=month, income=round(income, 2), expense=round(expense, 2),
                 saving=round(income - expense, 2), budget_cap=cap, percent_used=percent,
                 over_budget=over)


# =============== users (Admin only) ===============
def get_users(admin):
    if not is_admin(admin):
        return db.fail(NO_ACCESS)
    conn = db.get_connection()
    rows = conn.execute("SELECT id_user, full_name, username, role FROM Users").fetchall()
    conn.close()
    return db.ok("Users loaded.", users=[dict(r) for r in rows])


def add_user(admin, full_name, username, password, role="User"):
    if not is_admin(admin):
        return db.fail(NO_ACCESS)
    if not full_name or not username or not password or len(password) < 4:
        return db.fail("Name, username and password (4+ characters) are required.")
    if role not in ("Admin", "User"):
        return db.fail("Role must be Admin or User.")
    conn = db.get_connection()
    if conn.execute("SELECT 1 FROM Users WHERE username = ?", (username,)).fetchone():
        conn.close()
        return db.fail("Username already exists.")
    conn.execute("INSERT INTO Users (full_name, username, password, role) VALUES (?, ?, ?, ?)",
                 (full_name, username, hash_password(password), role))
    conn.commit()
    conn.close()
    return db.ok("User added.")


def update_user(admin, id_user, full_name, role):
    if not is_admin(admin):
        return db.fail(NO_ACCESS)
    if not full_name or role not in ("Admin", "User"):
        return db.fail("Name is required and role must be Admin or User.")
    conn = db.get_connection()
    if conn.execute("SELECT 1 FROM Users WHERE id_user = ?", (id_user,)).fetchone() is None:
        conn.close()
        return db.fail("User not found.")
    conn.execute("UPDATE Users SET full_name = ?, role = ? WHERE id_user = ?", (full_name, role, id_user))
    conn.commit()
    conn.close()
    return db.ok("User updated.")


def delete_user(admin, id_user):
    if not is_admin(admin):
        return db.fail(NO_ACCESS)
    if id_user == admin["id_user"]:
        return db.fail("You cannot delete your own account.")
    conn = db.get_connection()
    if conn.execute("SELECT 1 FROM Users WHERE id_user = ?", (id_user,)).fetchone() is None:
        conn.close()
        return db.fail("User not found.")
    # his transactions and budgets are deleted too (ON DELETE CASCADE in schema.sql)
    conn.execute("DELETE FROM Users WHERE id_user = ?", (id_user,))
    conn.commit()
    conn.close()
    return db.ok("User deleted with his data.")


# =============== categories (Admin only) ===============
def add_category(admin, name, cat_type):
    if not is_admin(admin):
        return db.fail(NO_ACCESS)
    if not name or len(name.strip()) < 2:
        return db.fail("Category name is required.")
    if cat_type not in ("Income", "Expense"):
        return db.fail("Type must be Income or Expense.")
    conn = db.get_connection()
    if conn.execute("SELECT 1 FROM Categories WHERE lower(name_category) = lower(?)", (name.strip(),)).fetchone():
        conn.close()
        return db.fail("Category already exists.")
    conn.execute("INSERT INTO Categories (name_category, type) VALUES (?, ?)", (name.strip(), cat_type))
    conn.commit()
    conn.close()
    return db.ok("Category added.")


def update_category(admin, id_category, name, cat_type):
    if not is_admin(admin):
        return db.fail(NO_ACCESS)
    if not name or len(name.strip()) < 2 or cat_type not in ("Income", "Expense"):
        return db.fail("Enter a valid name and type.")
    conn = db.get_connection()
    old = conn.execute("SELECT * FROM Categories WHERE id_category = ?", (id_category,)).fetchone()
    if old is None:
        conn.close()
        return db.fail("Category not found.")
    used = conn.execute("SELECT COUNT(*) FROM Transactions WHERE id_category = ?", (id_category,)).fetchone()[0]
    if used > 0 and old["type"] != cat_type:
        conn.close()
        return db.fail("Cannot change the type of a category that has transactions.")
    same = conn.execute("SELECT id_category FROM Categories WHERE lower(name_category) = lower(?)",
                        (name.strip(),)).fetchone()
    if same and same["id_category"] != id_category:
        conn.close()
        return db.fail("Category already exists.")
    conn.execute("UPDATE Categories SET name_category = ?, type = ? WHERE id_category = ?",
                 (name.strip(), cat_type, id_category))
    conn.commit()
    conn.close()
    return db.ok("Category updated.")


def delete_category(admin, id_category):
    if not is_admin(admin):
        return db.fail(NO_ACCESS)
    conn = db.get_connection()
    if conn.execute("SELECT 1 FROM Categories WHERE id_category = ?", (id_category,)).fetchone() is None:
        conn.close()
        return db.fail("Category not found.")
    used = conn.execute("SELECT COUNT(*) FROM Transactions WHERE id_category = ?", (id_category,)).fetchone()[0]
    if used > 0:
        conn.close()
        return db.fail("Cannot delete a category that is used by transactions.")
    conn.execute("DELETE FROM Categories WHERE id_category = ?", (id_category,))
    conn.commit()
    conn.close()
    return db.ok("Category deleted.")
