import os
import unittest
from datetime import date
from decimal import Decimal
from unittest.mock import patch

from database import Expense, ExpenseStore, database_config


class InputTests(unittest.TestCase):
    def test_currency_validation(self):
        for invalid in ("", "0", "-1", "3.141", "NaN", "Infinity", "10000000000"):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                Expense.from_form("2026-11-05", "Campus Cafe", "Lunch", "Food", invalid, "Cash")
        record = Expense.from_form("2026-11-05", " Campus Cafe ", "Lunch", "Food", "135.5", "Cash")
        self.assertEqual(record.payee, "Campus Cafe")
        self.assertEqual(record.amount, Decimal("135.50"))

    def test_requires_explicit_credentials(self):
        with patch.dict(os.environ, {}, clear=True), self.assertRaisesRegex(ValueError, "EXPENSE_DB_USER"):
            database_config()


@unittest.skipUnless(os.environ.get("EXPENSE_DB_NAME", "").endswith("_test"),
                     "Use a disposable database with a name ending in _test.")
class MySQLTests(unittest.TestCase):
    def setUp(self):
        self.store = ExpenseStore(database_config())
        self.assertEqual(self.store.list_expenses(), [], "Use an empty test database.")
        self.addCleanup(self.store.delete_all)

    def test_crud_and_persistence(self):
        first = Expense(date(2026, 11, 5), "Cafe", "Lunch", "Food", Decimal("4.10"), "Cash")
        second = Expense(date(2026, 11, 6), "Store", "Notebook", "Stationery", Decimal("1.20"), "Card")
        first_id = self.store.add(first)
        second_id = self.store.add(second)
        reopened = ExpenseStore(database_config())
        self.assertEqual(dict(reopened.list_expenses()), {first_id: first, second_id: second})
        changed = Expense(first.date, "O'Brien Cafe", "Breakfast", "Food", Decimal("5.50"), "Cash")
        self.assertTrue(reopened.update(first_id, changed))
        self.assertTrue(reopened.update(first_id, changed))
        self.assertFalse(reopened.update(0, changed))
        self.assertEqual(dict(self.store.list_expenses()), {first_id: changed, second_id: second})
        self.assertTrue(self.store.delete(first_id))
        self.assertFalse(self.store.delete(first_id))
        self.assertEqual(reopened.list_expenses(), [(second_id, second)])

    def test_chart_totals_and_bulk_delete(self):
        for category, amount in [("Food", "0.10"), ("Food", "0.20"), ("Travel", "2.01")]:
            self.store.add(Expense(date(2026, 11, 5), "Sample", "", category, Decimal(amount), "Cash"))
        self.assertEqual(self.store.category_totals(), [("Travel", Decimal("2.01")), ("Food", Decimal("0.30"))])
        self.assertEqual(self.store.delete_all(), 3)
        self.assertEqual(self.store.category_totals(), [])
        self.assertEqual(self.store.list_expenses(), [])
