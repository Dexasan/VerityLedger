import argparse
import json

from .ledger import Ledger, Posting, parse_amount


def main() -> None:
    parser = argparse.ArgumentParser(prog="verity", description="Auditable double-entry ledger")
    parser.add_argument("--db", default="ledger.db")
    commands = parser.add_subparsers(dest="command", required=True)
    account = commands.add_parser("account")
    account.add_argument("name")
    account.add_argument("--currency", default="EUR")
    post = commands.add_parser("post")
    post.add_argument("reference")
    post.add_argument("description")
    post.add_argument("debit")
    post.add_argument("credit")
    post.add_argument("amount")
    commands.add_parser("balances")
    commands.add_parser("verify")
    args = parser.parse_args()
    ledger = Ledger(args.db)
    if args.command == "account":
        print(ledger.create_account(args.name, args.currency))
    elif args.command == "post":
        amount = parse_amount(args.amount)
        print(ledger.post(args.reference, args.description, [
            Posting(args.debit, amount), Posting(args.credit, -amount)
        ]))
    elif args.command == "balances":
        print(json.dumps(ledger.trial_balance(), indent=2))
    elif args.command == "verify":
        print("event chain valid" if ledger.verify_chain() else "event chain compromised")
