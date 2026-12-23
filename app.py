import streamlit as st
import pandas as pd

from bank_backend import (
    Bank,
    BankError,
    ValidationError,
    AuthenticationError,
    StorageError,
)

# =====================================================
# PAGE CONFIG
# =====================================================

st.set_page_config(
    page_title="Nexa Bank | Digital Banking",
    page_icon="🏦",
    layout="wide",
    initial_sidebar_state="expanded",
)

bank = Bank("data.json")


# =====================================================
# STYLING
# =====================================================

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&display=swap');

html, body, [class*="css"] {
    font-family: 'DM Sans', sans-serif;
}

.stApp {
    background: #f4f7fb;
}

[data-testid="stSidebar"] {
    background: #102235;
}

[data-testid="stSidebar"] * {
    color: #f7fafc !important;
}

.hero {
    background: linear-gradient(120deg, #102235 0%, #176b68 100%);
    padding: 30px 34px;
    border-radius: 20px;
    color: white;
    margin-bottom: 26px;
    box-shadow: 0 12px 30px rgba(16, 34, 53, .12);
}

.hero h1 {
    font-size: 34px;
    font-weight: 700;
    margin: 0;
}

.hero p {
    color: #d5e8e7;
    margin: 7px 0 0 0;
}

.metric-card {
    background: white;
    border: 1px solid #e6ebf1;
    border-radius: 16px;
    padding: 20px;
    min-height: 112px;
    box-shadow: 0 5px 18px rgba(25, 40, 60, .04);
}

.metric-label {
    color: #718096;
    font-size: 13px;
}

.metric-value {
    color: #132a40;
    font-size: 25px;
    font-weight: 700;
    margin-top: 8px;
}

.section-card {
    background: white;
    border: 1px solid #e6ebf1;
    border-radius: 16px;
    padding: 20px;
}

div[data-testid="stForm"] {
    background: white;
    border: 1px solid #e6ebf1;
    padding: 22px;
    border-radius: 16px;
}

.stButton button, .stDownloadButton button {
    border-radius: 10px;
    font-weight: 600;
}

.footer {
    color: #7b8794;
    font-size: 12px;
    text-align: center;
    padding: 18px 0 8px;
}
</style>
""", unsafe_allow_html=True)


# =====================================================
# SESSION STATE
# =====================================================

if "account_number" not in st.session_state:
    st.session_state.account_number = None

if "notice" not in st.session_state:
    st.session_state.notice = None

if "notice_type" not in st.session_state:
    st.session_state.notice_type = "success"


def notify(message, kind="success"):
    st.session_state.notice = message
    st.session_state.notice_type = kind


def show_notice():
    if st.session_state.notice:
        if st.session_state.notice_type == "error":
            st.error(st.session_state.notice)
        elif st.session_state.notice_type == "warning":
            st.warning(st.session_state.notice)
        else:
            st.success(st.session_state.notice)
        st.session_state.notice = None


def format_money(value):
    return f"₹{value:,.2f}"


# =====================================================
# HEADER
# =====================================================

st.markdown("""
<div class="hero">
    <h1>🏦 Nexa Bank</h1>
    <p>Simple, thoughtful digital banking — built with Python.</p>
</div>
""", unsafe_allow_html=True)

show_notice()


# =====================================================
# AUTHENTICATION SCREENS
# =====================================================

if st.session_state.account_number is None:

    intro, auth = st.columns([1.05, 1], gap="large")

    with intro:
        st.markdown("## Banking, made simpler.")
        st.write(
            "Manage your demo account, keep track of transactions, "
            "and explore a clean digital banking experience."
        )

        st.markdown("""
        - 🔐 Account login with a PIN
        - 💳 Deposit and withdrawal
        - 📊 Transaction history
        - 👤 Profile management
        """)

        st.info(
            "Student project only. Do not use real banking details "
            "or a PIN that you use elsewhere."
        )

    with auth:
        login_tab, signup_tab = st.tabs(["Sign in", "Open an account"])

        with login_tab:
            st.subheader("Welcome back")

            with st.form("login_form"):
                account_number = st.text_input(
                    "Account number",
                    placeholder="NX12345678",
                )
                pin = st.text_input(
                    "4-digit PIN",
                    type="password",
                    max_chars=4,
                )
                login = st.form_submit_button(
                    "Sign in",
                    type="primary",
                    use_container_width=True,
                )

            if login:
                try:
                    account = bank.authenticate(account_number, pin)
                    st.session_state.account_number = account["account_number"]
                    notify(f"Welcome back, {account['name']}!")
                    st.rerun()
                except BankError as exc:
                    st.error(str(exc))

        with signup_tab:
            st.subheader("Create your account")

            with st.form("signup_form", clear_on_submit=True):
                name = st.text_input("Full name")
                age = st.number_input(
                    "Age",
                    min_value=1,
                    max_value=120,
                    value=18,
                )
                email = st.text_input("Email address")
                pin1 = st.text_input(
                    "Create a 4-digit PIN",
                    type="password",
                    max_chars=4,
                )
                pin2 = st.text_input(
                    "Confirm your PIN",
                    type="password",
                    max_chars=4,
                )
                create = st.form_submit_button(
                    "Create account",
                    type="primary",
                    use_container_width=True,
                )

            if create:
                if pin1 != pin2:
                    st.error("The PINs do not match.")
                else:
                    try:
                        account = bank.create_account(
                            name=name,
                            age=age,
                            email=email,
                            pin=pin1,
                        )
                        st.success("Your account was created successfully.")
                        st.write("Your account number:")
                        st.code(account["account_number"])
                        st.info("Keep this account number safe. Use it to sign in.")
                    except BankError as exc:
                        st.error(str(exc))


# =====================================================
# CUSTOMER DASHBOARD
# =====================================================

else:

    try:
        account = bank.get_account(st.session_state.account_number)
    except BankError:
        st.session_state.account_number = None
        notify("Your account could not be found. Please sign in again.", "error")
        st.rerun()

    with st.sidebar:
        st.markdown("## 🏦 Nexa Bank")
        st.caption("CUSTOMER PORTAL")
        st.divider()

        st.write(f"**{account['name']}**")
        st.caption(account["account_number"])

        page = st.radio(
            "MENU",
            [
                "Overview",
                "Deposit",
                "Withdraw",
                "Transactions",
                "Profile",
            ],
            label_visibility="collapsed",
        )

        st.divider()

        if st.button("Log out", use_container_width=True):
            st.session_state.account_number = None
            notify("You have been logged out.")
            st.rerun()

        st.caption("Nexa Bank · Demo edition")

    # -------------------------------------------------
    # OVERVIEW
    # -------------------------------------------------

    if page == "Overview":

        st.title(f"Hello, {account['name']} 👋")
        st.caption("Here's what's happening with your account.")

        transactions = account["transactions"]

        c1, c2, c3 = st.columns(3)

        with c1:
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-label">Available balance</div>
                <div class="metric-value">{format_money(account['balance'])}</div>
            </div>
            """, unsafe_allow_html=True)

        with c2:
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-label">Total transactions</div>
                <div class="metric-value">{len(transactions)}</div>
            </div>
            """, unsafe_allow_html=True)

        with c3:
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-label">Member since</div>
                <div class="metric-value">{account['created_at']}</div>
            </div>
            """, unsafe_allow_html=True)

        st.write("")
        st.subheader("Recent activity")

        if transactions:
            recent_df = pd.DataFrame(transactions[-5:][::-1])
            recent_df = recent_df[
                ["date", "type", "amount", "balance_after", "note"]
            ]
            recent_df.columns = [
                "Date",
                "Transaction",
                "Amount (₹)",
                "Balance after (₹)",
                "Note",
            ]
            st.dataframe(
                recent_df,
                use_container_width=True,
                hide_index=True,
            )
        else:
            st.info("Your recent transactions will appear here.")

    # -------------------------------------------------
    # DEPOSIT
    # -------------------------------------------------

    elif page == "Deposit":

        st.title("Deposit money")
        st.caption("Add funds to your demo account.")

        with st.form("deposit_form"):
            amount = st.number_input(
                "Amount (₹)",
                min_value=0.0,
                max_value=100000.0,
                value=500.0,
                step=100.0,
            )
            note = st.text_input(
                "Description",
                placeholder="Monthly savings",
            )
            submit = st.form_submit_button(
                "Confirm deposit",
                type="primary",
                use_container_width=True,
            )

        if submit:
            try:
                updated = bank.deposit(
                    account["account_number"],
                    amount,
                    note,
                )
                notify(
                    f"{format_money(amount)} deposited successfully. "
                    f"New balance: {format_money(updated['balance'])}"
                )
                st.rerun()
            except BankError as exc:
                st.error(str(exc))

    # -------------------------------------------------
    # WITHDRAW
    # -------------------------------------------------

    elif page == "Withdraw":

        st.title("Withdraw money")
        st.metric(
            "Available balance",
            format_money(account["balance"]),
        )

        with st.form("withdraw_form"):
            amount = st.number_input(
                "Amount (₹)",
                min_value=0.0,
                max_value=100000.0,
                value=500.0,
                step=100.0,
            )
            note = st.text_input(
                "Description",
                placeholder="Personal expense",
            )
            submit = st.form_submit_button(
                "Confirm withdrawal",
                type="primary",
                use_container_width=True,
            )

        if submit:
            try:
                updated = bank.withdraw(
                    account["account_number"],
                    amount,
                    note,
                )
                notify(
                    f"{format_money(amount)} withdrawn successfully. "
                    f"Remaining balance: {format_money(updated['balance'])}"
                )
                st.rerun()
            except BankError as exc:
                st.error(str(exc))

    # -------------------------------------------------
    # TRANSACTION HISTORY
    # -------------------------------------------------

    elif page == "Transactions":

        st.title("Transaction history")
        history = bank.transaction_history(account["account_number"])

        if history:
            df = pd.DataFrame(history)

            display_columns = [
                "transaction_id",
                "date",
                "type",
                "amount",
                "balance_after",
                "note",
            ]

            df = df[display_columns]
            df.columns = [
                "Transaction ID",
                "Date",
                "Type",
                "Amount (₹)",
                "Balance after (₹)",
                "Note",
            ]

            st.dataframe(
                df,
                use_container_width=True,
                hide_index=True,
            )

            csv = df.to_csv(index=False).encode("utf-8")

            st.download_button(
                "⬇ Download transaction history",
                data=csv,
                file_name=f"{account['account_number']}_transactions.csv",
                mime="text/csv",
            )
        else:
            st.info("No transactions have been made yet.")

    # -------------------------------------------------
    # PROFILE
    # -------------------------------------------------

    elif page == "Profile":

        st.title("Profile settings")

        with st.form("profile_form"):
            name = st.text_input(
                "Full name",
                value=account["name"],
            )
            email = st.text_input(
                "Email",
                value=account["email"],
            )
            new_pin = st.text_input(
                "New PIN (leave blank to keep current PIN)",
                type="password",
                max_chars=4,
            )

            save = st.form_submit_button(
                "Save changes",
                type="primary",
                use_container_width=True,
            )

        if save:
            try:
                bank.update_profile(
                    account["account_number"],
                    name,
                    email,
                    new_pin or None,
                )
                notify("Profile updated successfully.")
                st.rerun()
            except BankError as exc:
                st.error(str(exc))

        st.divider()
        st.subheader("Account information")

        st.write(f"**Account number:** `{account['account_number']}`")
        st.write(f"**Age:** {account['age']}")
        st.write(f"**Member since:** {account['created_at']}")

        st.divider()
        st.subheader("Close account")

        st.warning(
            "This permanently deletes your demo account and its transaction history."
        )

        with st.form("delete_account_form"):
            delete_pin = st.text_input(
                "Enter your PIN to confirm",
                type="password",
                max_chars=4,
            )
            confirm = st.checkbox("I understand this action cannot be undone.")
            delete = st.form_submit_button(
                "Delete my account",
                disabled=not confirm,
            )

        if delete:
            try:
                bank.delete_account(
                    account["account_number"],
                    delete_pin,
                )
                st.session_state.account_number = None
                notify("Your account has been deleted.")
                st.rerun()
            except BankError as exc:
                st.error(str(exc))


# =====================================================
# FOOTER
# =====================================================

st.markdown("""
<div class="footer">
    Nexa Bank · Educational project built with Python & Streamlit.<br>
    Not a real banking service. Do not use real financial credentials.
</div>
""", unsafe_allow_html=True)
