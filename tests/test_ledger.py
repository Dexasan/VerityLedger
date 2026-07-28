import tempfile
import unittest

from verityledger import Ledger, LedgerError
from verityledger.ledger import Posting, parse_amount


class LedgerTests(unittest.TestCase):
    def setUp(self):
        self.ledger = Ledger()
        self.cash = self.ledger.create_account("Cash")
        self.revenue = self.ledger.create_account("Revenue")

    def test_balanced_transaction_updates_both_accounts(self):
        self.ledger.post("invoice-100", "Consulting", [
            Posting(self.cash, 250_00), Posting(self.revenue, -250_00)
        ])
        self.assertEqual(self.ledger.balance(self.cash), 250_00)
        self.assertEqual(self.ledger.balance(self.revenue), -250_00)

    def test_unbalanced_transaction_is_rejected_atomically(self):
        with self.assertRaisesRegex(LedgerError, "balance"):
            self.ledger.post("broken", "Invalid", [
                Posting(self.cash, 100), Posting(self.revenue, -90)
            ])
        self.assertEqual(self.ledger.balance(self.cash), 0)

    def test_reference_is_idempotency_boundary(self):
        entries = [Posting(self.cash, 500), Posting(self.revenue, -500)]
        self.ledger.post("unique-ref", "First", entries)
        with self.assertRaisesRegex(LedgerError, "duplicate"):
            self.ledger.post("unique-ref", "Repeated", entries)

    def test_audit_chain_detects_tampering(self):
        self.assertTrue(self.ledger.verify_chain())
        self.ledger.connection.execute("UPDATE events SET payload = '{}' WHERE sequence = 1")
        self.assertFalse(self.ledger.verify_chain())

    def test_money_parser_uses_decimal_arithmetic(self):
        self.assertEqual(parse_amount("10.10"), 1010)

    def test_money_parser_rejects_non_finite_values(self):
        for value in ("NaN", "Infinity", "-Infinity"):
            with self.subTest(value=value), self.assertRaisesRegex(LedgerError, "finite"):
                parse_amount(value)


if __name__ == "__main__":
    unittest.main()
