from __future__ import annotations

import hashlib
import json
import sqlite3
import uuid
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from typing import Iterable


class LedgerError(ValueError):
    pass


@dataclass(frozen=True)
class Posting:
    account: str
    amount_minor: int
    currency: str = "EUR"


class Ledger:
    """Small double-entry ledger with a tamper-evident event chain."""

    def __init__(self, path: str = ":memory:"):
        self.connection = sqlite3.connect(path)
        self.connection.row_factory = sqlite3.Row
        self.connection.execute("PRAGMA foreign_keys = ON")
        self.connection.executescript("""
            CREATE TABLE IF NOT EXISTS accounts (
                id TEXT PRIMARY KEY, name TEXT NOT NULL, currency TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS transactions (
                id TEXT PRIMARY KEY, reference TEXT NOT NULL UNIQUE,
                description TEXT NOT NULL, created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS postings (
                transaction_id TEXT NOT NULL REFERENCES transactions(id),
                account_id TEXT NOT NULL REFERENCES accounts(id),
                amount_minor INTEGER NOT NULL, currency TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS events (
                sequence INTEGER PRIMARY KEY AUTOINCREMENT, kind TEXT NOT NULL,
                payload TEXT NOT NULL, previous_hash TEXT NOT NULL,
                event_hash TEXT NOT NULL UNIQUE, occurred_at TEXT NOT NULL
            );
        """)

    def create_account(self, name: str, currency: str = "EUR") -> str:
        if not name.strip():
            raise LedgerError("account name cannot be empty")
        account_id = f"acc_{uuid.uuid4().hex[:12]}"
        now = _now()
        with self.connection:
            self.connection.execute(
                "INSERT INTO accounts VALUES (?, ?, ?, ?)",
                (account_id, name.strip(), currency.upper(), now),
            )
            self._append_event("account.created", {
                "id": account_id, "name": name.strip(), "currency": currency.upper()
            }, now)
        return account_id

    def post(self, reference: str, description: str, postings: Iterable[Posting]) -> str:
        entries = list(postings)
        if len(entries) < 2:
            raise LedgerError("a transaction requires at least two postings")
        currencies = {entry.currency for entry in entries}
        if len(currencies) != 1:
            raise LedgerError("cross-currency transactions require an FX clearing account")
        if sum(entry.amount_minor for entry in entries) != 0:
            raise LedgerError("postings must balance to zero")
        transaction_id = f"txn_{uuid.uuid4().hex[:12]}"
        now = _now()
        try:
            with self.connection:
                self.connection.execute(
                    "INSERT INTO transactions VALUES (?, ?, ?, ?)",
                    (transaction_id, reference, description, now),
                )
                for entry in entries:
                    account = self.connection.execute(
                        "SELECT currency FROM accounts WHERE id = ?", (entry.account,)
                    ).fetchone()
                    if not account:
                        raise LedgerError(f"unknown account: {entry.account}")
                    if account["currency"] != entry.currency:
                        raise LedgerError("posting currency does not match account")
                    self.connection.execute(
                        "INSERT INTO postings VALUES (?, ?, ?, ?)",
                        (transaction_id, entry.account, entry.amount_minor, entry.currency),
                    )
                self._append_event("transaction.posted", {
                    "id": transaction_id, "reference": reference,
                    "description": description, "postings": [asdict(item) for item in entries],
                }, now)
        except sqlite3.IntegrityError as error:
            raise LedgerError(f"duplicate reference: {reference}") from error
        return transaction_id

    def balance(self, account_id: str) -> int:
        row = self.connection.execute(
            "SELECT COALESCE(SUM(amount_minor), 0) AS balance FROM postings WHERE account_id = ?",
            (account_id,),
        ).fetchone()
        return int(row["balance"])

    def trial_balance(self) -> list[dict]:
        rows = self.connection.execute("""
            SELECT a.id, a.name, a.currency, COALESCE(SUM(p.amount_minor), 0) AS balance
            FROM accounts a LEFT JOIN postings p ON p.account_id = a.id
            GROUP BY a.id ORDER BY a.created_at
        """).fetchall()
        return [dict(row) for row in rows]

    def verify_chain(self) -> bool:
        previous = "GENESIS"
        for row in self.connection.execute("SELECT * FROM events ORDER BY sequence"):
            expected = _hash(previous, row["kind"], row["payload"], row["occurred_at"])
            if row["previous_hash"] != previous or row["event_hash"] != expected:
                return False
            previous = row["event_hash"]
        return True

    def _append_event(self, kind: str, payload: dict, occurred_at: str) -> None:
        encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"))
        row = self.connection.execute(
            "SELECT event_hash FROM events ORDER BY sequence DESC LIMIT 1"
        ).fetchone()
        previous = row["event_hash"] if row else "GENESIS"
        event_hash = _hash(previous, kind, encoded, occurred_at)
        self.connection.execute(
            "INSERT INTO events(kind, payload, previous_hash, event_hash, occurred_at) VALUES (?, ?, ?, ?, ?)",
            (kind, encoded, previous, event_hash, occurred_at),
        )


def parse_amount(value: str) -> int:
    try:
        decimal = Decimal(value)
        if not decimal.is_finite():
            raise LedgerError("amount must be finite")
        decimal = decimal.quantize(Decimal("0.01"))
    except InvalidOperation as error:
        raise LedgerError("amount must be numeric") from error
    return int(decimal * 100)


def _now() -> str:
    return datetime.now(UTC).isoformat()


def _hash(previous: str, kind: str, payload: str, occurred_at: str) -> str:
    return hashlib.sha256(f"{previous}|{kind}|{payload}|{occurred_at}".encode()).hexdigest()
