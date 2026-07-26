# VerityLedger

A compact double-entry accounting engine with SQLite transactions and a tamper-evident audit chain. The code emphasizes financial invariants over framework ceremony.

## Try it

```bash
python -m verityledger.cli --db demo.db account Cash
python -m verityledger.cli --db demo.db account Revenue
python -m verityledger.cli --db demo.db post invoice-100 "Consulting" ACC_CASH ACC_REVENUE 250.00
python -m verityledger.cli --db demo.db balances
python -m verityledger.cli --db demo.db verify
```

Use the account IDs printed by the first two commands.

## Guarantees

- Every transaction contains at least two postings.
- Posting amounts sum to exactly zero.
- Money uses integer minor units and `Decimal` input parsing.
- A unique business reference prevents duplicate posting.
- Accounts and postings share a currency.
- SQLite transactions make validation and persistence atomic.
- Audit events form a SHA-256 hash chain.

The project deliberately avoids floating-point money, mutable balances, and “fixing” posted transactions. A production system would reverse incorrect entries with compensating transactions.

Run the test suite with `python -m unittest discover -s tests -v`.

See [design notes](docs/DESIGN.md) and [threat model](docs/THREAT_MODEL.md).
