import pandas as pd
from db import get_connection


def get_balance(user_id: int) -> float:
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT balance FROM users WHERE id = ?", (user_id,)
        ).fetchone()
        return float(row["balance"]) if row else 0.0
    finally:
        conn.close()


def deposit(user_id: int, email: str, amount: float) -> tuple[bool, str]:
    if amount <= 0:
        return False, "Amount must be greater than 0."

    conn = get_connection()
    try:
        conn.execute("BEGIN")
        conn.execute(
            "UPDATE users SET balance = balance + ? WHERE id = ?",
            (amount, user_id),
        )
        conn.execute(
            "INSERT INTO transactions (from_acct, to_acct, type, amount) VALUES (?, ?, ?, ?)",
            ("CASH", email, "DEPOSIT", amount),
        )
        conn.commit()
        return True, f"Deposited ₹{amount:.2f} successfully."
    except Exception as e:
        conn.rollback()
        return False, f"Deposit failed: {e}"
    finally:
        conn.close()


def withdraw(user_id: int, email: str, amount: float) -> tuple[bool, str]:
    if amount <= 0:
        return False, "Amount must be greater than 0."

    conn = get_connection()
    try:
        conn.execute("BEGIN")
        row = conn.execute(
            "SELECT balance FROM users WHERE id = ?", (user_id,)
        ).fetchone()
        if not row or float(row["balance"]) < amount:
            conn.rollback()
            return False, "Insufficient balance."

        conn.execute(
            "UPDATE users SET balance = balance - ? WHERE id = ?",
            (amount, user_id),
        )
        conn.execute(
            "INSERT INTO transactions (from_acct, to_acct, type, amount) VALUES (?, ?, ?, ?)",
            (email, "CASH", "WITHDRAW", amount),
        )
        conn.commit()
        return True, f"Withdrew ₹{amount:.2f} successfully."
    except Exception as e:
        conn.rollback()
        return False, f"Withdrawal failed: {e}"
    finally:
        conn.close()


def transfer_funds(
    sender_id: int, sender_email: str, receiver_email: str, amount: float
) -> tuple[bool, str]:
    receiver_email = receiver_email.strip().lower()
    if amount <= 0:
        return False, "Amount must be greater than 0."
    if receiver_email == sender_email.lower():
        return False, "You cannot transfer money to your own account."

    conn = get_connection()
    try:
        conn.execute("BEGIN")

        sender = conn.execute(
            "SELECT id, balance FROM users WHERE id = ?", (sender_id,)
        ).fetchone()
        receiver = conn.execute(
            "SELECT id, email FROM users WHERE email = ?", (receiver_email,)
        ).fetchone()

        if not receiver:
            conn.rollback()
            return False, "Receiver account not found."
        if not sender or float(sender["balance"]) < amount:
            conn.rollback()
            return False, "Insufficient balance."

        conn.execute(
            "UPDATE users SET balance = balance - ? WHERE id = ?",
            (amount, sender_id),
        )
        conn.execute(
            "UPDATE users SET balance = balance + ? WHERE id = ?",
            (amount, receiver["id"]),
        )
        conn.execute(
            "INSERT INTO transactions (from_acct, to_acct, type, amount) VALUES (?, ?, ?, ?)",
            (sender_email, receiver_email, "TRANSFER", amount),
        )

        conn.commit()
        return True, f"Transferred ₹{amount:.2f} to {receiver_email}."
    except Exception as e:
        conn.rollback()
        return False, f"Transfer failed: {e}"
    finally:
        conn.close()


def get_transactions_df(email: str) -> pd.DataFrame:
    conn = get_connection()
    try:
        query = """
            SELECT id, created_at, type, from_acct, to_acct, amount
            FROM transactions
            WHERE from_acct = ? OR to_acct = ?
            ORDER BY id DESC
        """
        df = pd.read_sql_query(query, conn, params=(email, email))
        return df
    finally:
        conn.close()