import hashlib
import hmac
import os
import sqlite3
import streamlit as st
from db import get_connection


def hash_password(password: str, salt: bytes | None = None) -> str:
    if salt is None:
        salt = os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 100000)
    return f"{salt.hex()}${digest.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        salt_hex, digest_hex = stored_hash.split("$")
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(digest_hex)
        actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 100000)
        return hmac.compare_digest(actual, expected)
    except Exception:
        return False


def signup_user(name: str, email: str, password: str) -> tuple[bool, str]:
    name = name.strip()
    email = email.strip().lower()

    if not name or not email or len(password) < 6:
        return False, "Name, valid email, and 6+ char password required."

    pw_hash = hash_password(password)
    conn = get_connection()
    try:
        conn.execute(
            "INSERT INTO users (name, email, password_hash, balance) VALUES (?, ?, ?, 0.0)",
            (name, email, pw_hash),
        )
        conn.commit()
        return True, "Account created! Please log in."
    except sqlite3.IntegrityError:
        return False, "Email already registered."
    finally:
        conn.close()


def login_user(email: str, password: str) -> tuple[bool, str]:
    email = email.strip().lower()
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT id, name, email, password_hash, balance FROM users WHERE email = ?",
            (email,),
        ).fetchone()
    finally:
        conn.close()

    if not row or not verify_password(password, row["password_hash"]):
        return False, "Invalid email or password."

    st.session_state["user"] = {
        "id": row["id"],
        "name": row["name"],
        "email": row["email"],
        "balance": float(row["balance"]),
    }
    return True, f"Welcome, {row['name']}!"


def logout_user():
    st.session_state.pop("user", None)