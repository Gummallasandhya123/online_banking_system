import streamlit as st
from db import init_db
from auth import signup_user, login_user, logout_user
from banking import get_balance, deposit, withdraw, transfer_funds, get_transactions_df

st.set_page_config(page_title="Online Banking System", page_icon="🏦", layout="centered")
init_db()

# ---------- Sidebar ----------
with st.sidebar:
    st.title("🏦 Online Banking")
    if "user" in st.session_state:
        u = st.session_state["user"]
        st.write(f"**User:** {u['name']}")
        st.write(f"**Email:** {u['email']}")
        if st.button("Logout", use_container_width=True):
            logout_user()
            st.rerun()
    else:
        st.info("Please log in or create an account to continue.")

# ---------- Logged Out View ----------
if "user" not in st.session_state:
    st.header("Welcome to Online Banking System")
    tab_login, tab_signup = st.tabs(["Login", "Signup"])

    with tab_login:
        email = st.text_input("Email", key="li_email")
        password = st.text_input("Password", type="password", key="li_pw")
        if st.button("Login", type="primary"):
            ok, msg = login_user(email, password)
            if ok:
                st.success(msg)
                st.rerun()
            else:
                st.error(msg)

    with tab_signup:
        name = st.text_input("Full Name", key="su_name")
        email = st.text_input("Email", key="su_email")
        password = st.text_input("Password (min 6 chars)", type="password", key="su_pw")
        if st.button("Create Account", type="primary"):
            ok, msg = signup_user(name, email, password)
            if ok:
                st.success(msg)
            else:
                st.error(msg)

# ---------- Logged In Dashboard ----------
else:
    user = st.session_state["user"]
    current_balance = get_balance(user["id"])
    st.session_state["user"]["balance"] = current_balance

    st.header(f"Welcome, {user['name']} 👋")
    st.metric(label="Available Balance", value=f"₹{current_balance:,.2f}")

    tab_dep, tab_wd, tab_tr, tab_hist = st.tabs(
        ["Deposit", "Withdraw", "Transfer", "History"]
    )

    with tab_dep:
        dep_amt = st.number_input("Deposit Amount (₹)", min_value=1.0, step=100.0, key="dep_amt")
        if st.button("Deposit Money", type="primary"):
            ok, msg = deposit(user["id"], user["email"], dep_amt)
            if ok:
                st.success(msg)
                st.rerun()
            else:
                st.error(msg)

    with tab_wd:
        wd_amt = st.number_input("Withdraw Amount (₹)", min_value=1.0, step=100.0, key="wd_amt")
        if st.button("Withdraw Money", type="primary"):
            ok, msg = withdraw(user["id"], user["email"], wd_amt)
            if ok:
                st.success(msg)
                st.rerun()
            else:
                st.error(msg)

    with tab_tr:
        receiver = st.text_input("Receiver Email", key="tr_email")
        tr_amt = st.number_input("Transfer Amount (₹)", min_value=1.0, step=100.0, key="tr_amt")
        if st.button("Send Money", type="primary"):
            ok, msg = transfer_funds(user["id"], user["email"], receiver, tr_amt)
            if ok:
                st.success(msg)
                st.rerun()
            else:
                st.error(msg)

    with tab_hist:
        df = get_transactions_df(user["email"])
        if df.empty:
            st.info("No transactions yet.")
        else:
            st.dataframe(df, use_container_width=True, hide_index=True)
            csv_data = df.to_csv(index=False).encode("utf-8")
            st.download_button(
                label="Download Statement (CSV)",
                data=csv_data,
                file_name="bank_statement.csv",
                mime="text/csv",
            )