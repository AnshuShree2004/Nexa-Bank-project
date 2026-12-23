"""
Nexa Bank - Backend
Educational project only. Uses local JSON storage, not suitable for real banking.
"""

import hashlib
import json
import secrets
import string
import tempfile
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any


class BankError(Exception):
    """Base exception for expected banking errors."""


class ValidationError(BankError):
    pass


class AccountNotFoundError(BankError):
    pass


class AuthenticationError(BankError):
    pass


class InsufficientBalanceError(BankError):
    pass


class StorageError(BankError):
    pass


class Bank:
    def __init__(self, database: str = "data.json"):
        self.database = Path(database)
        self.data = self._load_data()

    # ---------- Storage ----------

    def _load_data(self) -> list[dict[str, Any]]:
        if not self.database.exists():
            self._write_data([])
            return []

        try:
            raw = self.database.read_text(encoding="utf-8").strip()
            records = json.loads(raw) if raw else []
            if not isinstance(records, list):
                raise StorageError("The database must contain a JSON list.")

            migrated = []
            changed = False
            for item in records:
                if not isinstance(item, dict):
                    raise StorageError("A database record is not a valid account.")
                account, was_migrated = self._normalise_account(item)
                migrated.append(account)
                changed = changed or was_migrated

            if changed:
                self._write_data(migrated)
            return migrated

        except (OSError, json.JSONDecodeError) as exc:
            raise StorageError(
                f"Could not read {self.database}: {exc}. "
                "Back up the file and check its contents."
            ) from exc

    def _write_data(self, accounts: list[dict[str, Any]]) -> None:
        """Write atomically so an interrupted write is less likely to corrupt JSON."""
        self.database.parent.mkdir(parents=True, exist_ok=True)
        temp_path = None
        try:
            with tempfile.NamedTemporaryFile(
                "w",
                encoding="utf-8",
                dir=self.database.parent,
                delete=False,
                suffix=".tmp",
            ) as temp:
                json.dump(accounts, temp, indent=4)
                temp.flush()
                temp_path = Path(temp.name)

            temp_path.replace(self.database)

        except OSError as exc:
            if temp_path and temp_path.exists():
                temp_path.unlink(missing_ok=True)
            raise StorageError(f"Could not save database: {exc}") from exc

    def _save(self) -> None:
        self._write_data(self.data)

    # ---------- Data migration / normalisation ----------

    def _normalise_account(self, old: dict[str, Any]) -> tuple[dict[str, Any], bool]:
        """Convert records from the user's original project to the new schema."""
        changed = False

        account_number = old.get("account_number", old.get("AccNo"))
        name = old.get("name", old.get("Name", ""))
        email = old.get("email", old.get("Email", ""))
        age = old.get("age", old.get("Age", 18))

        if not account_number:
            raise StorageError("An account is missing its account number.")

        account = {
            "account_number": str(account_number).upper(),
            "name": str(name),
            "age": int(age),
            "email": str(email).lower(),
            "balance_paise": 0,
            "created_at": old.get(
                "created_at", datetime.now().strftime("%d %b %Y")
            ),
            "transactions": old.get("transactions", []),
        }

       old_balance = old.get("balance_paise")
  if old_balance is None:
            old_balance = old.get("Balance", 0)
            account["balance_paise"] = self._to_paise(old_balance, allow_zero=True)
            changed = True
        else:
            account["balance_paise"] = int(old_balance)

        if "pin_hash" in old and "pin_salt" in old:
            account["pin_hash"] = old["pin_hash"]
            account["pin_salt"] = old["pin_salt"]
        else:
            # One-time migration of the original project's plain-text PIN.
            old_pin = str(old.get("Pin", old.get("pin", "")))
            if not old_pin.isdigit() or len(old_pin) != 4:
                raise StorageError(
                    f"Account {account_number} has an invalid legacy PIN. "
                    "Fix or remove that record before continuing."
                )
            salt, digest = self._hash_pin(old_pin)
            account["pin_salt"] = salt
            account["pin_hash"] = digest
            changed = True

        # Keep transaction records from the newer schema only when valid.
        if not isinstance(account["transactions"], list):
            account["transactions"] = []
            changed = True

        # Legacy records contain fields that should no longer be stored.
        if set(old.keys()) != set(account.keys()):
            changed = True

        return account, changed

    # ---------- Validation and helpers ----------

   
  @staticmethod
    def _to_paise(amount: Any, allow_zero: bool = False) -> int:
        try:
            value = Decimal(str(amount))
        except (InvalidOperation, ValueError):
            raise ValidationError("Enter a valid amount.")

        if not value.is_finite() or (value < 0 if allow_zero else value <= 0):
            msg = "Amount cannot be negative." if allow_zero else "Amount must be greater than zero."
            raise ValidationError(msg)

        if value != value.quantize(Decimal("0.01")):
            raise ValidationError("Amount can have at most two decimal places.")

        return int(value * 100)

    @staticmethod
    def _hash_pin(pin: str, salt: str | None = None) -> tuple[str, str]:
        salt = salt or secrets.token_hex(16)
        digest = hashlib.pbkdf2_hmac(
            "sha256", pin.encode("utf-8"), salt.encode("utf-8"), 250_000
        ).hex()
        return salt, digest

    @classmethod
    def _verify_pin(cls, pin: str, account: dict[str, Any]) -> bool:
        _, entered = cls._hash_pin(pin, account["pin_salt"])
        return secrets.compare_digest(entered, account["pin_hash"])

    def _generate_account_number(self) -> str:
        existing = {a["account_number"] for a in self.data}
        while True:
            candidate = "NX" + "".join(
                secrets.choice(string.digits) for _ in range(8)
            )
            if candidate not in existing:
                return candidate

    def _find(self, account_number: str) -> dict[str, Any]:
        number = account_number.strip().upper()
        for account in self.data:
            if account["account_number"] == number:
                return account
        raise AccountNotFoundError("Account not found.")

    @staticmethod
    def _public_account(account: dict[str, Any]) -> dict[str, Any]:
        """Return account details without PIN hash or salt."""
        return {
            "account_number": account["account_number"],
            "name": account["name"],
            "age": account["age"],
            "email": account["email"],
            "balance": account["balance_paise"] / 100,
            "created_at": account["created_at"],
            "transactions": list(account.get("transactions", [])),
        }

    @staticmethod
    def _validate_pin(pin: str) -> None:
        if not isinstance(pin, str) or not pin.isdigit() or len(pin) != 4:
            raise ValidationError("PIN must contain exactly four digits.")

    @staticmethod
    def _validate_email(email: str) -> str:
        email = email.strip().lower()
        if "@" not in email or "." not in email.rsplit("@", 1)[-1]:
            raise ValidationError("Enter a valid email address.")
        return email

    @staticmethod
    def _add_transaction(
        account: dict[str, Any],
        transaction_type: str,
        amount_paise: int,
        note: str = "",
    ) -> None:
        account.setdefault("transactions", []).append({
            "transaction_id": "TX" + secrets.token_hex(5).upper(),
            "date": datetime.now().strftime("%d %b %Y, %I:%M %p"),
            "type": transaction_type,
            "amount": amount_paise / 100,
            "balance_after": account["balance_paise"] / 100,
            "note": note.strip()[:120],
        })

    # ---------- Public banking operations ----------

    def create_account(
        self, name: str, age: int, email: str, pin: str
    ) -> dict[str, Any]:
        name = name.strip()
        if not name:
            raise ValidationError("Name cannot be empty.")
        if int(age) < 18:
            raise ValidationError("Account holder must be at least 18.")
        email = self._validate_email(email)
        self._validate_pin(pin)

        if any(a["email"].lower() == email for a in self.data):
            raise ValidationError("An account with this email already exists.")

        salt, digest = self._hash_pin(pin)
        account = {
            "account_number": self._generate_account_number(),
            "name": name,
            "age": int(age),
            "email": email,
            "pin_salt": salt,
            "pin_hash": digest,
            "balance_paise": 0,
            "created_at": datetime.now().strftime("%d %b %Y"),
            "transactions": [],
        }

        self.data.append(account)
        self._save()
        return self._public_account(account)

    def authenticate(self, account_number: str, pin: str) -> dict[str, Any]:
        self._validate_pin(pin)
        account = self._find(account_number)
        if not self._verify_pin(pin, account):
            raise AuthenticationError("Incorrect account number or PIN.")
        return self._public_account(account)

    def get_account(self, account_number: str) -> dict[str, Any]:
        return self._public_account(self._find(account_number))

    def deposit(
        self, account_number: str, amount: Any, note: str = ""
    ) -> dict[str, Any]:
        account = self._find(account_number)
        amount_paise = self._to_paise(amount)
        if amount_paise > 10_000_000:
            raise ValidationError("Maximum deposit per transaction is ₹100,000.")

        account["balance_paise"] += amount_paise
        self._add_transaction(account, "Deposit", amount_paise, note)
        self._save()
        return self._public_account(account)

    def withdraw(
        self, account_number: str, amount: Any, note: str = ""
    ) -> dict[str, Any]:
        account = self._find(account_number)
        amount_paise = self._to_paise(amount)
        if amount_paise > 10_000_000:
            raise ValidationError("Maximum withdrawal per transaction is ₹100,000.")
        if amount_paise > account["balance_paise"]:
            raise InsufficientBalanceError("Insufficient account balance.")

        account["balance_paise"] -= amount_paise
        self._add_transaction(account, "Withdrawal", amount_paise, note)
        self._save()
        return self._public_account(account)

    def update_profile(
        self,
        account_number: str,
        name: str,
        email: str,
        new_pin: str | None = None,
    ) -> dict[str, Any]:
        account = self._find(account_number)
        name = name.strip()
        if not name:
            raise ValidationError("Name cannot be empty.")

        email = self._validate_email(email)
        if any(
            a["email"] == email and a["account_number"] != account["account_number"]
            for a in self.data
        ):
            raise ValidationError("That email is already used by another account.")

        if new_pin:
            self._validate_pin(new_pin)
            salt, digest = self._hash_pin(new_pin)
            account["pin_salt"] = salt
            account["pin_hash"] = digest

        account["name"] = name
        account["email"] = email
        self._save()
        return self._public_account(account)

    def delete_account(self, account_number: str, pin: str) -> None:
        self._validate_pin(pin)
        account = self._find(account_number)
        if not self._verify_pin(pin, account):
            raise AuthenticationError("Incorrect PIN. Account was not deleted.")

        self.data.remove(account)
        self._save()

    def transaction_history(self, account_number: str) -> list[dict[str, Any]]:
        account = self._find(account_number)
        return list(reversed(account.get("transactions", [])))
