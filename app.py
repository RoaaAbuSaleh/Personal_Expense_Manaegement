# app.py - Tier 2 API (Flask). It only calls the backend modules in src/; SQL stays there.
import os
import secrets
from functools import wraps

from flask import Flask, jsonify, request, send_from_directory, session

from src import db
from src.auth import login_sample as auth
from src.catalog import search_sample as search
from src.transactions import crud_sample as crud
from src.admin import reports_sample as reports

FRONTEND = os.path.join(os.path.dirname(os.path.abspath(__file__)), "frontend")


def create_app():
    app = Flask(__name__, static_folder=None)
    app.secret_key = os.environ.get("MONEYWISE_SECRET") or secrets.token_hex(32)
    app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax")
    db.create_database()

    def reply(result, ok_code=200):
        """Turn a backend result dict into an HTTP response."""
        if result.get("success"):
            return jsonify(result), ok_code
        code = 403 if "403" in result["message"] else 404 if "not found" in result["message"].lower() else 400
        return jsonify(result), code

    def login_required(fn):
        @wraps(fn)
        def wrapper(*a, **kw):
            if "user" not in session:
                return jsonify(db.fail("Please log in first.")), 401
            return fn(*a, **kw)
        return wrapper

    def me():
        return session["user"]      # identity comes from the server session, never from the request

    def body():
        return request.get_json(silent=True) or {}

    # ---------- frontend files ----------
    @app.get("/")
    def index():
        return send_from_directory(FRONTEND, "index.html")

    @app.get("/<path:name>")
    def assets(name):
        if name.startswith("api/"):
            return jsonify(db.fail("Not found.")), 404
        return send_from_directory(FRONTEND, name)

    # ---------- FR-1 auth ----------
    @app.post("/api/login")
    def login():
        d = body()
        result = auth.login(str(d.get("username") or ""), str(d.get("password") or ""))
        if result["success"]:
            session.clear()
            session["user"] = result["user"]
            return jsonify(result)
        return jsonify(result), 401

    @app.post("/api/logout")
    def logout():
        session.clear()
        return jsonify(db.ok("Logged out."))

    @app.get("/api/me")
    def whoami():
        if "user" not in session:
            return jsonify(db.fail("Not logged in.")), 401
        return jsonify(db.ok("Logged in.", user=me(), page="admin" if auth.is_admin(me()) else "transactions"))

    # ---------- FR-2 search ----------
    @app.get("/api/categories")
    @login_required
    def categories():
        return jsonify(db.ok("Categories loaded.", categories=search.get_categories()))

    @app.get("/api/transactions")
    @login_required
    def list_transactions():
        cat = request.args.get("category")
        if cat and not cat.isdigit():
            return jsonify(db.fail("Category is invalid.")), 400
        return reply(search.search_transactions(me()["id_user"], request.args.get("month") or None,
                                                int(cat) if cat else None, request.args.get("type") or None))

    # ---------- FR-3 / FR-4 transactions ----------
    @app.post("/api/transactions")
    @login_required
    def create_transaction():
        d = body()
        return reply(crud.add_transaction(me()["id_user"], d.get("id_category"), d.get("amount"),
                                          d.get("date"), d.get("note") or ""), 201)

    @app.put("/api/transactions/<int:tid>")
    @login_required
    def edit_transaction(tid):
        d = body()
        return reply(crud.update_transaction(me()["id_user"], tid, d.get("amount"), d.get("id_category"),
                                             d.get("date"), d.get("note")))

    @app.delete("/api/transactions/<int:tid>")
    @login_required
    def remove_transaction(tid):
        return reply(crud.delete_transaction(me()["id_user"], tid))

    # ---------- FR-5 budget and report ----------
    @app.get("/api/report/<month>")
    @login_required
    def report(month):
        return reply(reports.get_report(me()["id_user"], month))

    @app.put("/api/budget/<month>")
    @login_required
    def budget(month):
        return reply(reports.set_budget(me()["id_user"], month, body().get("budget_cap")))

    # ---------- Admin (the backend checks the role again in every function) ----------
    @app.get("/api/admin/users")
    @login_required
    def users():
        return reply(reports.get_users(me()))

    @app.post("/api/admin/users")
    @login_required
    def new_user():
        d = body()
        return reply(reports.add_user(me(), d.get("full_name"), d.get("username"), d.get("password"),
                                      d.get("role") or "User"), 201)

    @app.put("/api/admin/users/<int:uid>")
    @login_required
    def edit_user(uid):
        d = body()
        return reply(reports.update_user(me(), uid, d.get("full_name"), d.get("role")))

    @app.delete("/api/admin/users/<int:uid>")
    @login_required
    def remove_user(uid):
        return reply(reports.delete_user(me(), uid))

    @app.post("/api/admin/categories")
    @login_required
    def new_category():
        d = body()
        return reply(reports.add_category(me(), d.get("name"), d.get("type")), 201)

    @app.put("/api/admin/categories/<int:cid>")
    @login_required
    def edit_category(cid):
        d = body()
        return reply(reports.update_category(me(), cid, d.get("name"), d.get("type")))

    @app.delete("/api/admin/categories/<int:cid>")
    @login_required
    def remove_category(cid):
        return reply(reports.delete_category(me(), cid))

    return app


if __name__ == "__main__":
    create_app().run(host="127.0.0.1", port=5000, debug=False)
