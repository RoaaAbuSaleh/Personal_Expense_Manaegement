# test_mvp_sample.py - unit tests TC-01 to TC-05
# Run from the main folder:  python -m unittest discover -s tests -t . -v
import os
import shutil
import sqlite3
import tempfile
import unittest

from src import db
from src.auth import login_sample as auth
from src.catalog import search_sample as search
from src.transactions import crud_sample as crud
from src.admin import reports_sample as reports


class BaseTest(unittest.TestCase):
    def setUp(self):
        # every test uses its own temporary database, so the real one is not touched
        self.folder = tempfile.mkdtemp()
        db.DB_PATH = os.path.join(self.folder, "test.db")
        db.create_database()
        # the team schema has hashed passwords we do not know, so each test sets "1234" for the 3 demo users
        conn = sqlite3.connect(db.DB_PATH)
        conn.execute("UPDATE Users SET password = ?", (auth.hash_password("1234"),))
        conn.commit()
        conn.close()
        self.sara = auth.login("sara123", "1234")["user"]      # id 1, User
        self.noor = auth.login("noor456", "1234")["user"]      # id 2, User
        self.admin = auth.login("rayan_admin", "1234")["user"]  # id 3, Admin

    def tearDown(self):
        shutil.rmtree(self.folder, ignore_errors=True)

    def count(self, sql, values=()):
        conn = sqlite3.connect(db.DB_PATH)
        number = conn.execute(sql, values).fetchone()[0]
        conn.close()
        return number


class TestTC01Login(BaseTest):
    def test_user_login_ok(self):
        r = auth.login("sara123", "1234")
        self.assertTrue(r["success"])
        self.assertEqual(r["page"], "transactions")

    def test_admin_login_goes_to_admin_page(self):
        self.assertEqual(auth.login("rayan_admin", "1234")["page"], "admin")

    def test_wrong_password(self):
        r = auth.login("sara123", "9999")
        self.assertFalse(r["success"])
        self.assertEqual(r["message"], "Incorrect username or password.")

    def test_unknown_username(self):
        self.assertFalse(auth.login("nobody", "1234")["success"])

    def test_empty_fields(self):
        self.assertFalse(auth.login("", "")["success"])
        self.assertFalse(auth.login("sara123", "")["success"])

    def test_sql_injection_does_not_work(self):
        self.assertFalse(auth.login("' OR '1'='1", "' OR '1'='1")["success"])

    def test_password_not_returned(self):
        self.assertNotIn("password", auth.login("sara123", "1234")["user"])

    def test_password_saved_as_hash(self):
        saved = sqlite3.connect(db.DB_PATH).execute(
            "SELECT password FROM Users WHERE username = 'sara123'").fetchone()[0]
        self.assertNotEqual(saved, "1234")
        self.assertEqual(len(saved), 64)

    def test_user_is_not_admin(self):
        self.assertFalse(auth.is_admin(self.sara))
        self.assertTrue(auth.is_admin(self.admin))


class TestTC02Search(BaseTest):
    def test_all_transactions_and_totals(self):
        r = search.search_transactions(1)
        self.assertEqual(len(r["transactions"]), 4)
        self.assertEqual(r["total_income"], 1000)
        self.assertEqual(r["total_expense"], 40)

    def test_filter_by_type(self):
        r = search.search_transactions(1, tx_type="Expense")
        self.assertEqual(len(r["transactions"]), 2)
        self.assertEqual(r["total_income"], 0)

    def test_filter_by_category(self):
        r = search.search_transactions(1, id_category=1)
        self.assertEqual(r["transactions"][0]["category"], "Food")
        self.assertEqual(len(r["transactions"]), 1)

    def test_filter_by_month(self):
        crud.add_transaction(1, 1, 10, "2026-10-03")
        self.assertEqual(len(search.search_transactions(1, month="2026-10")["transactions"]), 1)
        self.assertEqual(len(search.search_transactions(1, month="2026-11")["transactions"]), 4)

    def test_all_filters_together(self):
        r = search.search_transactions(1, "2026-11", 2, "Expense")
        self.assertEqual(r["transactions"][0]["note"], "Bus")

    def test_no_result(self):
        r = search.search_transactions(1, month="2020-01")
        self.assertTrue(r["success"])
        self.assertEqual(r["transactions"], [])

    def test_user_sees_only_his_data(self):
        r = search.search_transactions(2)
        self.assertEqual(len(r["transactions"]), 2)
        for t in r["transactions"]:
            self.assertNotEqual(t["note"], "Lunch")

    def test_bad_month_or_type(self):
        self.assertFalse(search.search_transactions(1, month="2026-13")["success"])
        self.assertFalse(search.search_transactions(1, tx_type="Other")["success"])

    def test_categories_list(self):
        self.assertEqual(len(search.get_categories()), 6)


class TestTC03Create(BaseTest):
    def test_add_expense(self):
        r = crud.add_transaction(1, 1, 30, "2026-11-12", "Dinner")
        self.assertTrue(r["success"])
        self.assertEqual(r["message"], "Transaction saved successfully.")
        self.assertFalse(r["budget_exceeded"])

    def test_row_is_really_in_database(self):
        r = crud.add_transaction(1, 1, 30, "2026-11-12", "Dinner")
        self.assertEqual(self.count("SELECT COUNT(*) FROM Transactions WHERE id_transaction = ? AND id_user = 1",
                                    (r["id_transaction"],)), 1)

    def test_add_income(self):
        self.assertTrue(crud.add_transaction(1, 5, 200, "2026-11-12")["success"])
        self.assertEqual(reports.get_report(1, "2026-11")["income"], 1200)

    def test_warning_when_over_cap(self):
        r = crud.add_transaction(1, 4, 980, "2026-11-12")     # cap 1000, already spent 40
        self.assertTrue(r["success"])
        self.assertTrue(r["budget_exceeded"])
        self.assertEqual(r["warning"], "Monthly budget exceeded!")

    def test_no_warning_exactly_on_cap(self):
        self.assertFalse(crud.add_transaction(1, 1, 960, "2026-11-12")["budget_exceeded"])

    def test_income_has_no_warning(self):
        self.assertFalse(crud.add_transaction(1, 5, 9000, "2026-11-12")["budget_exceeded"])

    def test_no_cap_no_warning(self):
        self.assertFalse(crud.add_transaction(1, 1, 9000, "2026-09-01")["budget_exceeded"])

    def test_bad_amounts(self):
        for bad in (0, -5, "abc", "", None, 1.234):
            self.assertFalse(crud.add_transaction(1, 1, bad, "2026-11-12")["success"], repr(bad))

    def test_bad_dates(self):
        for bad in ("2026-02-30", "11/12/2026", "", None, "hello"):
            self.assertFalse(crud.add_transaction(1, 1, 10, bad)["success"], repr(bad))

    def test_category_missing_or_wrong(self):
        self.assertFalse(crud.add_transaction(1, None, 10, "2026-11-12")["success"])
        self.assertFalse(crud.add_transaction(1, 999, 10, "2026-11-12")["success"])

    def test_note_too_long(self):
        self.assertFalse(crud.add_transaction(1, 1, 10, "2026-11-12", "x" * 256)["success"])

    def test_wrong_input_saves_nothing(self):
        crud.add_transaction(1, 1, -1, "2026-11-12")
        self.assertEqual(self.count("SELECT COUNT(*) FROM Transactions WHERE id_user = 1"), 4)


class TestTC04Update(BaseTest):
    def test_update_amount_and_note(self):
        self.assertTrue(crud.update_transaction(1, 3, amount=50, note="Big lunch")["success"])
        t = crud.get_transaction(1, 3)
        self.assertEqual(t["amount"], 50)
        self.assertEqual(t["note"], "Big lunch")

    def test_totals_change_after_update(self):
        crud.update_transaction(1, 3, amount=50)          # it was 25
        r = reports.get_report(1, "2026-11")
        self.assertEqual(r["expense"], 65)
        self.assertEqual(r["saving"], 935)

    def test_update_category_and_date(self):
        crud.update_transaction(1, 3, id_category=3, date="2026-11-20")
        t = crud.get_transaction(1, 3)
        self.assertEqual((t["id_category"], t["date_transaction"]), (3, "2026-11-20"))

    def test_bad_update_is_rejected(self):
        self.assertFalse(crud.update_transaction(1, 3, amount=-4)["success"])
        self.assertFalse(crud.update_transaction(1, 3, amount=0)["success"])
        self.assertFalse(crud.update_transaction(1, 3, date="2026-99-99")["success"])

    def test_old_value_stays_after_bad_update(self):
        crud.update_transaction(1, 3, amount=-4)
        self.assertEqual(crud.get_transaction(1, 3)["amount"], 25)

    def test_cannot_change_expense_to_income(self):
        self.assertFalse(crud.update_transaction(1, 3, id_category=5)["success"])

    def test_update_can_give_warning(self):
        self.assertTrue(crud.update_transaction(1, 3, amount=1500)["budget_exceeded"])

    def test_delete(self):
        self.assertTrue(crud.delete_transaction(1, 3)["success"])
        self.assertIsNone(crud.get_transaction(1, 3))

    def test_totals_change_after_delete(self):
        crud.delete_transaction(1, 3)
        self.assertEqual(reports.get_report(1, "2026-11")["expense"], 15)

    def test_delete_missing_transaction(self):
        crud.delete_transaction(1, 3)
        self.assertFalse(crud.delete_transaction(1, 3)["success"])
        self.assertFalse(crud.update_transaction(1, 999, amount=5)["success"])

    def test_user_cannot_touch_other_users_transaction(self):
        self.assertFalse(crud.update_transaction(1, 6, amount=1)["success"])   # 6 is Noor's
        self.assertFalse(crud.delete_transaction(1, 6)["success"])
        self.assertEqual(self.count("SELECT amount FROM Transactions WHERE id_transaction = 6"), 120)


class TestTC05AdminReports(BaseTest):
    def test_report_numbers(self):
        r = reports.get_report(1, "2026-11")
        self.assertEqual((r["income"], r["expense"], r["saving"]), (1000, 40, 960))
        self.assertEqual(r["percent_used"], 4.0)
        self.assertFalse(r["over_budget"])

    def test_set_cap_new_month(self):
        self.assertTrue(reports.set_budget(1, "2026-12", 500)["success"])
        self.assertEqual(reports.get_report(1, "2026-12")["budget_cap"], 500)

    def test_set_cap_again_replaces_old(self):
        reports.set_budget(1, "2026-11", 200)
        self.assertEqual(reports.get_report(1, "2026-11")["budget_cap"], 200)
        self.assertEqual(self.count("SELECT COUNT(*) FROM Budgets WHERE id_user = 1 AND month = 11"), 1)

    def test_indicator_over_budget(self):
        reports.set_budget(1, "2026-11", 30)
        r = reports.get_report(1, "2026-11")
        self.assertTrue(r["over_budget"])
        self.assertGreater(r["percent_used"], 100)

    def test_bad_cap_and_month(self):
        for bad in (0, -100, "abc", None):
            self.assertFalse(reports.set_budget(1, "2026-11", bad)["success"], repr(bad))
        self.assertFalse(reports.set_budget(1, "2026-13", 100)["success"])
        self.assertFalse(reports.get_report(1, "hello")["success"])

    def test_month_without_cap(self):
        r = reports.get_report(1, "2026-08")
        self.assertIsNone(r["budget_cap"])
        self.assertFalse(r["over_budget"])

    def test_admin_lists_users(self):
        users = reports.get_users(self.admin)["users"]
        self.assertEqual(len(users), 3)
        self.assertNotIn("password", users[0])

    def test_admin_adds_user_and_he_can_login(self):
        self.assertTrue(reports.add_user(self.admin, "Hala Hussein", "hala_h", "abcd")["success"])
        self.assertTrue(auth.login("hala_h", "abcd")["success"])

    def test_admin_add_user_errors(self):
        self.assertFalse(reports.add_user(self.admin, "Copy", "sara123", "abcd")["success"])
        self.assertFalse(reports.add_user(self.admin, "Bad Role", "badrole", "abcd", "Boss")["success"])
        self.assertFalse(reports.add_user(self.admin, "Short", "short_pw", "12")["success"])

    def test_admin_updates_user(self):
        self.assertTrue(reports.update_user(self.admin, 1, "Sara A.", "Admin")["success"])
        self.assertEqual(auth.login("sara123", "1234")["user"]["role"], "Admin")
        self.assertFalse(reports.update_user(self.admin, 99, "Nobody", "User")["success"])

    def test_admin_deletes_user_with_his_data(self):
        self.assertTrue(reports.delete_user(self.admin, 2)["success"])
        self.assertEqual(self.count("SELECT COUNT(*) FROM Transactions WHERE id_user = 2"), 0)
        self.assertEqual(self.count("SELECT COUNT(*) FROM Budgets WHERE id_user = 2"), 0)

    def test_admin_cannot_delete_himself(self):
        self.assertFalse(reports.delete_user(self.admin, 3)["success"])

    def test_admin_adds_category(self):
        self.assertTrue(reports.add_category(self.admin, "Health", "Expense")["success"])
        self.assertEqual(len(search.get_categories()), 7)

    def test_category_errors(self):
        self.assertFalse(reports.add_category(self.admin, "Food", "Expense")["success"])
        self.assertFalse(reports.add_category(self.admin, "X", "Expense")["success"])
        self.assertFalse(reports.add_category(self.admin, "Travel", "Other")["success"])

    def test_admin_renames_category(self):
        self.assertTrue(reports.update_category(self.admin, 4, "Clothes", "Expense")["success"])
        self.assertEqual(self.count("SELECT COUNT(*) FROM Categories WHERE name_category = 'Clothes'"), 1)

    def test_used_category_type_cannot_change(self):
        self.assertFalse(reports.update_category(self.admin, 1, "Food", "Income")["success"])

    def test_delete_unused_category(self):
        self.assertTrue(reports.delete_category(self.admin, 3)["success"])      # Study

    def test_used_category_cannot_be_deleted(self):
        self.assertFalse(reports.delete_category(self.admin, 1)["success"])     # Food
        self.assertEqual(self.count("SELECT COUNT(*) FROM Categories WHERE id_category = 1"), 1)

    def test_normal_user_is_blocked_from_all_admin_functions(self):
        blocked = [
            reports.get_users(self.sara),
            reports.add_user(self.sara, "Bad Guy", "badguy", "abcd"),
            reports.update_user(self.sara, 1, "Hack", "Admin"),
            reports.delete_user(self.sara, 2),
            reports.add_category(self.sara, "Hack", "Income"),
            reports.update_category(self.sara, 1, "Hack", "Expense"),
            reports.delete_category(self.sara, 3),
        ]
        for r in blocked:
            self.assertFalse(r["success"])
            self.assertIn("403", r["message"])
        self.assertEqual(self.count("SELECT COUNT(*) FROM Users"), 3)


class TestTC06Api(BaseTest):
    """Frontend-to-backend integration: the same HTTP calls that frontend/script.js makes."""

    def setUp(self):
        super().setUp()
        from app import create_app
        self.app = create_app()
        self.app.config["TESTING"] = True
        self.c = self.app.test_client()

    def login(self, client, user="sara123", pw="1234"):
        return client.post("/api/login", json={"username": user, "password": pw})

    def test_frontend_files_are_served(self):
        for path, word in (("/", b"MoneyWise"), ("/script.js", b"/api/"), ("/style.css", b"--green")):
            r = self.c.get(path)
            self.assertEqual(r.status_code, 200, path)
            self.assertIn(word, r.data)

    def test_frontend_does_not_use_local_storage(self):
        self.assertNotIn(b"localStorage", self.c.get("/script.js").data)

    def test_login_logout_and_session(self):
        self.assertEqual(self.c.get("/api/transactions").status_code, 401)
        r = self.login(self.c)
        self.assertEqual(r.get_json()["page"], "transactions")
        self.assertNotIn("password", r.get_json()["user"])
        self.assertEqual(self.c.get("/api/me").status_code, 200)
        self.c.post("/api/logout")
        self.assertEqual(self.c.get("/api/me").status_code, 401)

    def test_wrong_login_is_401(self):
        self.assertEqual(self.login(self.c, pw="bad").status_code, 401)
        self.assertEqual(self.c.post("/api/login", data="not json").status_code, 401)

    def test_admin_goes_to_admin_page(self):
        self.assertEqual(self.login(self.c, "rayan_admin").get_json()["page"], "admin")

    def test_list_and_filter_over_http(self):
        self.login(self.c)
        r = self.c.get("/api/transactions?month=2026-11&type=Expense").get_json()
        self.assertEqual(len(r["transactions"]), 2)
        self.assertEqual(r["total_expense"], 40)
        self.assertEqual(self.c.get("/api/transactions?month=bad").status_code, 400)
        self.assertEqual(self.c.get("/api/transactions?category=x").status_code, 400)

    def test_user_cannot_see_or_change_other_users_data(self):
        self.login(self.c)
        notes = [t["note"] for t in self.c.get("/api/transactions").get_json()["transactions"]]
        self.assertNotIn("Groceries", notes)
        self.assertEqual(self.c.put("/api/transactions/6", json={"amount": 1}).status_code, 404)
        self.assertEqual(self.c.delete("/api/transactions/6").status_code, 404)

    def test_add_edit_delete_persist_in_database(self):
        self.login(self.c)
        r = self.c.post("/api/transactions", json={"id_category": 1, "amount": "12.5", "date": "2026-11-15", "note": "Snack"})
        self.assertEqual(r.status_code, 201)
        tid = r.get_json()["id_transaction"]
        self.assertEqual(self.count("SELECT COUNT(*) FROM Transactions WHERE id_transaction = ?", (tid,)), 1)
        self.assertEqual(self.c.put("/api/transactions/%d" % tid, json={"amount": 20}).status_code, 200)
        self.assertEqual(self.count("SELECT amount FROM Transactions WHERE id_transaction = ?", (tid,)), 20)
        # a brand-new client (like a page refresh in a new browser session) still sees the data
        other = self.app.test_client()
        self.login(other)
        self.assertIn(tid, [t["id_transaction"] for t in other.get("/api/transactions").get_json()["transactions"]])
        self.assertEqual(self.c.delete("/api/transactions/%d" % tid).status_code, 200)
        self.assertEqual(self.count("SELECT COUNT(*) FROM Transactions WHERE id_transaction = ?", (tid,)), 0)

    def test_bad_input_returns_400_and_saves_nothing(self):
        self.login(self.c)
        for bad in ({"id_category": 1, "amount": -1, "date": "2026-11-15"},
                    {"id_category": 1, "amount": "inf", "date": "2026-11-15"},
                    {"id_category": None, "amount": 5, "date": "2026-11-15"},
                    {"id_category": 1, "amount": 5, "date": "2026-02-30"}):
            self.assertEqual(self.c.post("/api/transactions", json=bad).status_code, 400, bad)
        self.assertEqual(self.count("SELECT COUNT(*) FROM Transactions WHERE id_user = 1"), 4)

    def test_budget_warning_and_report_over_http(self):
        self.login(self.c)
        r = self.c.post("/api/transactions", json={"id_category": 4, "amount": 980, "date": "2026-11-12"}).get_json()
        self.assertEqual(r["warning"], "Monthly budget exceeded!")
        rep = self.c.get("/api/report/2026-11").get_json()
        self.assertTrue(rep["over_budget"])
        self.assertGreater(rep["percent_used"], 100)
        self.assertEqual(self.c.put("/api/budget/2026-11", json={"budget_cap": 5000}).status_code, 200)
        self.assertFalse(self.c.get("/api/report/2026-11").get_json()["over_budget"])
        self.assertEqual(self.c.put("/api/budget/2026-11", json={"budget_cap": 0}).status_code, 400)
        self.assertEqual(self.count("SELECT budget_cap FROM Budgets WHERE id_user = 1 AND month = 11"), 5000)

    def test_user_gets_403_on_every_admin_route(self):
        self.login(self.c)
        calls = [self.c.get("/api/admin/users"),
                 self.c.post("/api/admin/users", json={"full_name": "X Y", "username": "xy", "password": "abcd"}),
                 self.c.put("/api/admin/users/2", json={"full_name": "Hack", "role": "Admin"}),
                 self.c.delete("/api/admin/users/2"),
                 self.c.post("/api/admin/categories", json={"name": "Hack", "type": "Income"}),
                 self.c.put("/api/admin/categories/1", json={"name": "Hack", "type": "Expense"}),
                 self.c.delete("/api/admin/categories/3")]
        for r in calls:
            self.assertEqual(r.status_code, 403)
        self.assertEqual(self.count("SELECT COUNT(*) FROM Users"), 3)

    def test_anonymous_gets_401_on_admin_routes(self):
        self.assertEqual(self.c.get("/api/admin/users").status_code, 401)

    def test_admin_manages_users_and_categories_over_http(self):
        self.login(self.c, "rayan_admin")
        self.assertEqual(len(self.c.get("/api/admin/users").get_json()["users"]), 3)
        self.assertEqual(self.c.post("/api/admin/users", json={"full_name": "Hala Hussein", "username": "hala_h", "password": "abcd"}).status_code, 201)
        self.assertTrue(self.login(self.app.test_client(), "hala_h", "abcd").get_json()["success"])
        self.assertEqual(self.c.post("/api/admin/categories", json={"name": "Health", "type": "Expense"}).status_code, 201)
        self.assertEqual(self.c.post("/api/admin/categories", json={"name": "Food", "type": "Expense"}).status_code, 400)
        self.assertEqual(self.c.delete("/api/admin/users/2").status_code, 200)
        self.assertEqual(self.count("SELECT COUNT(*) FROM Transactions WHERE id_user = 2"), 0)
        self.assertEqual(self.c.delete("/api/admin/users/3").status_code, 400)

    def test_sql_injection_over_http(self):
        r = self.login(self.c, "' OR '1'='1", "' OR '1'='1")
        self.assertEqual(r.status_code, 401)
        self.login(self.c)
        self.assertEqual(self.c.get("/api/transactions?month=2026-11' OR '1'='1").status_code, 400)

    def test_unknown_api_route_is_json_404(self):
        self.assertEqual(self.c.get("/api/nothing").status_code, 404)


class TestTC07Persistence(BaseTest):
    def test_data_survives_reopening_database(self):
        crud.add_transaction(1, 1, 7, "2026-11-20", "Persist")
        conn = sqlite3.connect(db.DB_PATH)
        row = conn.execute("SELECT amount FROM Transactions WHERE note = 'Persist'").fetchone()
        conn.close()
        self.assertEqual(row[0], 7)

    def test_foreign_keys_are_enforced(self):
        conn = db.get_connection()
        with self.assertRaises(sqlite3.IntegrityError):
            conn.execute("INSERT INTO Transactions (id_user,id_category,amount,date_transaction) VALUES (999,1,5,'2026-11-01')")
        conn.close()

    def test_only_four_tables(self):
        names = {r[0] for r in sqlite3.connect(db.DB_PATH).execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")}
        self.assertEqual(names, {"Users", "Categories", "Transactions", "Budgets"})


if __name__ == "__main__":
    unittest.main()
