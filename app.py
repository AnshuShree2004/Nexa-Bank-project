import streamlit as st

from bank_backend import Bank, BankError

st.set_page_config(
    page_title="Nexa Bank",
    page_icon="🏦",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
        .block-container {
            padding-top: 2rem;
            padding-bottom: 2.5rem;
        }
        .bank-hero {
            background: linear-gradient(135deg, #0f172a 0%, #1e3a5f 100%);
            color: #f8fafc;
            padding: 1.5rem 1.75rem;
            border-radius: 14px;
            margin-bottom: 1.25rem;
            border: 1px solid rgba(255, 255, 255, 0.08);
        }
        .bank-hero h1 {
            margin: 0;
            font-size: 1.75rem;
            font-weight: 700;
            color: #ffffff;
        }
        .bank-hero p {
            margin: 0.35rem 0 0 0;
            color: #cbd5e1;
            font-size: 0.95rem;
        }
        .account-pill {
            display: inline-block;
            background: rgba(255, 255, 255, 0.12);
            color: #e2e8f0;
            padding: 0.25rem 0.7rem;
            border-radius: 999px;
            font-size: 0.85rem;
            margin-top: 0.65rem;
            font-family: monospace;
        }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_resource
def get_bank() -> Bank:
    return Bank("data.json")


def format_money(value: float) -> str:
    return f"₹{value:,.2f}"


def current_account(bank: Bank) -> dict | None:
    acc_no = st.session_state.get("logged_in_account")
    if not acc_no:
        return None
    try:
        return bank.get_account(acc_no)
    except BankError:
        st.session_state.pop("logged_in_account", None)
        return None


def logout() -> None:
    st.session_state.pop("logged_in_account", None)
    st.session_state.pop("created_account_number", None)


def render_auth_screen(bank: Bank) -> None:
    st.markdown(
        """
        <div class="bank-hero">
            <h1>Nexa Bank</h1>
            <p>Simple, clean personal banking — sign in to manage funds or open a new account.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    tab_login, tab_signup = st.tabs(["Sign in", "Open an account"])

    with tab_login:
        with st.form("login_form"):
            acc_no = st.text_input("Account Number", placeholder="e.g. NX12345678")
            pin = st.text_input("4-Digit PIN", type="password", max_chars=4)
            submitted = st.form_submit_button("Sign in", type="primary", use_container_width=True)

        if submitted:
            try:
                account = bank.authenticate(acc_no, pin)
                st.session_state["logged_in_account"] = account["account_number"]
                st.session_state.pop("created_account_number", None)
                st.rerun()
            except BankError as exc:
                st.error(str(exc))

    with tab_signup:
        if created_acc := st.session_state.get("created_account_number"):
            st.success("Account created! Save this account number before signing in.")
            st.code(created_acc, language=None)

        with st.form("signup_form", clear_on_submit=True):
            name = st.text_input("Full Name")
            age = st.number_input("Age", min_value=18, max_value=120, value=20, step=1)
            email = st.text_input("Email Address", placeholder="you@example.com")
            pin = st.text_input("Choose a 4-Digit PIN", type="password", max_chars=4)
            confirm_pin = st.text_input("Confirm PIN", type="password", max_chars=4)
            submitted = st.form_submit_button("Create Account", type="primary", use_container_width=True)

        if submitted:
            if pin != confirm_pin:
                st.error("PINs do not match.")
            else:
                try:
                    created = bank.create_account(name, int(age), email, pin)
                    st.session_state["created_account_number"] = created["account_number"]
                    st.rerun()
                except BankError as exc:
                    st.error(str(exc))


def render_dashboard(bank: Bank, account: dict) -> None:
    txns = bank.transaction_history(account["account_number"])
    total_deposited = sum(t["amount"] for t in txns if t["type"] == "Deposit")
    total_withdrawn = sum(t["amount"] for t in txns if t["type"] == "Withdrawal")

    st.markdown(
        f"""
        <div class="bank-hero">
            <h1>Welcome back, {account["name"]}</h1>
            <p>Member since {account["created_at"]} · {account["email"]}</p>
            <div class="account-pill">Account: {account["account_number"]}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Available Balance", format_money(account["balance"]))
    c2.metric("Total Deposited", format_money(total_deposited))
    c3.metric("Total Withdrawn", format_money(total_withdrawn))
    c4.metric("Transactions", len(txns))

    st.subheader("Recent Activity")
    if not txns:
        st.info("No transactions yet. Use Deposit or Withdraw in the sidebar to get started.")
    else:
        st.dataframe(txns[:10], use_container_width=True, hide_index=True)


def render_deposit(bank: Bank, account: dict) -> None:
    st.header("Deposit Funds")
    st.caption(f"Current balance: {format_money(account['balance'])}")

    with st.form("deposit_form", clear_on_submit=True):
        amount = st.number_input(
            "Amount (₹)",
            min_value=1.0,
            max_value=100000.0,
            value=500.0,
            step=100.0,
        )
        note = st.text_input("Note (optional)", placeholder="Salary, allowance, savings...")
        submitted = st.form_submit_button("Deposit", type="primary")

    if submitted:
        try:
            updated = bank.deposit(account["account_number"], amount, note)
            st.success(f"Deposited {format_money(amount)}. New balance: {format_money(updated['balance'])}")
        except BankError as exc:
            st.error(str(exc))


def render_withdraw(bank: Bank, account: dict) -> None:
    st.header("Withdraw Funds")
    st.caption(f"Current balance: {format_money(account['balance'])}")

    with st.form("withdraw_form", clear_on_submit=True):
        amount = st.number_input(
            "Amount (₹)",
            min_value=1.0,
            max_value=100000.0,
            value=500.0,
            step=100.0,
        )
        note = st.text_input("Note (optional)", placeholder="Groceries, rent, travel...")
        submitted = st.form_submit_button("Withdraw", type="primary")

    if submitted:
        try:
            updated = bank.withdraw(account["account_number"], amount, note)
            st.success(f"Withdrew {format_money(amount)}. New balance: {format_money(updated['balance'])}")
        except BankError as exc:
            st.error(str(exc))


def render_statement(bank: Bank, account: dict) -> None:
    st.header("Transaction Statement")
    txns = bank.transaction_history(account["account_number"])

    if not txns:
        st.info("No transactions recorded for this account.")
        return

    txn_filter = st.selectbox("Filter by type", ["All", "Deposit", "Withdrawal"])
    filtered = txns if txn_filter == "All" else [t for t in txns if t["type"] == txn_filter]

    st.dataframe(filtered, use_container_width=True, hide_index=True)


def render_settings(bank: Bank, account: dict) -> None:
    st.header("Account Settings")

    with st.form("profile_form"):
        name = st.text_input("Full Name", value=account["name"])
        email = st.text_input("Email Address", value=account["email"])
        new_pin = st.text_input(
            "New 4-Digit PIN (leave blank to keep current)",
            type="password",
            max_chars=4,
        )
        submitted = st.form_submit_button("Save Changes", type="primary")

    if submitted:
        try:
            bank.update_profile(
                account["account_number"],
                name,
                email,
                new_pin=new_pin or None,
            )
            st.success("Profile updated.")
            st.rerun()
        except BankError as exc:
            st.error(str(exc))

    st.divider()
    with st.expander("Danger Zone — Close Account"):
        st.warning("Closing your account permanently deletes your balance and transaction history.")
        with st.form("delete_form"):
            pin = st.text_input("Enter your 4-digit PIN to confirm", type="password", max_chars=4)
            confirm = st.checkbox("I understand this action cannot be undone.")
            submitted = st.form_submit_button("Close Account Permanently")

        if submitted:
            if not confirm:
                st.error("Please tick the confirmation box first.")
            else:
                try:
                    bank.delete_account(account["account_number"], pin)
                    logout()
                    st.success("Account closed.")
                    st.rerun()
                except BankError as exc:
                    st.error(str(exc))


def main() -> None:
    try:
        bank = get_bank()
    except BankError as exc:
        st.error(f"Database error: {exc}")
        st.stop()

    account = current_account(bank)
    if account is None:
        render_auth_screen(bank)
        return

    with st.sidebar:
        st.markdown("### Nexa Bank")
        st.caption(f"{account['name']} · `{account['account_number']}`")
        page = st.radio(
            "Navigation",
            ["Dashboard", "Deposit", "Withdraw", "Statement", "Settings"],
            label_visibility="collapsed",
        )
        st.divider()
        if st.button("Sign out", use_container_width=True):
            logout()
            st.rerun()

    if page == "Dashboard":
        render_dashboard(bank, account)
    elif page == "Deposit":
        render_deposit(bank, account)
    elif page == "Withdraw":
        render_withdraw(bank, account)
    elif page == "Statement":
        render_statement(bank, account)
    elif page == "Settings":
        render_settings(bank, account)


if __name__ == "__main__":
    main()