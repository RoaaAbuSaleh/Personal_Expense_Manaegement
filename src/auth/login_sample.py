# login_sample.py - FR-1: Sign in and roles
import hashlib

from src import db


def hash_password(password):
    # we never save the real password, only its SHA-256 hash
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def login(username, password):
    """READ the Users table and check the username and password."""
    if not username or not password:
        return db.fail("Username and password are required.")

    conn = db.get_connection()
    user = conn.execute("SELECT * FROM Users WHERE username = ?", (username.strip(),)).fetchone()
    conn.close()

    if user is None or user["password"] != hash_password(password):
        return db.fail("Incorrect username or password.")

    user_info = {"id_user": user["id_user"], "full_name": user["full_name"],
                 "username": user["username"], "role": user["role"]}
    # Admin goes to the admin panel, User goes to his transactions page
    page = "admin" if user["role"] == "Admin" else "transactions"
    return db.ok("Login successful.", user=user_info, page=page)


def is_admin(user):
    """Used before every admin action (NFR-3)."""
    return user is not None and user.get("role") == "Admin"
