from dataclasses import dataclass
from datetime import date as calendar_date
from decimal import Decimal, InvalidOperation
import os

import mysql.connector
from mysql.connector.constants import ClientFlag

CENT = Decimal("0.01")
MAX_AMOUNT = Decimal("9999999999.99")


@dataclass(frozen=True)
class Expense:
    date: calendar_date | None
    payee: str
    description: str
    category: str
    amount: Decimal | None
    payment_method: str

    @classmethod
    def from_form(cls, date, payee, description, category, amount, payment_method):
        payee = payee.strip()
        category = category.strip()
        payment_method = payment_method.strip()
        if not payee or not category or not payment_method:
            raise ValueError("Enter a payee, category, and payment method.")
        if len(payee) > 255 or len(category) > 80 or len(payment_method) > 255:
            raise ValueError("The payee, category, or payment method is too long.")

        try:
            expense_date = calendar_date.fromisoformat(date)
        except ValueError:
            raise ValueError("Enter a valid date in YYYY-MM-DD format.") from None
        if expense_date.year < 1000:
            raise ValueError("Enter a date in the year 1000 or later.")

        message = "Enter an amount greater than zero with up to two decimal places."
        try:
            value = Decimal(amount.strip())
        except InvalidOperation:
            raise ValueError(message) from None
        if not value.is_finite() or not 0 < value <= MAX_AMOUNT:
            raise ValueError(message)
        rounded = value.quantize(CENT)
        if rounded != value:
            raise ValueError(message)
        return cls(expense_date, payee, description.strip(), category, rounded, payment_method)

    def parameters(self):
        return self.date, self.payee, self.description, self.category, self.amount, self.payment_method


def database_config():
    user = os.environ.get("EXPENSE_DB_USER")
    password = os.environ.get("EXPENSE_DB_PASSWORD")
    if not user or not password:
        raise ValueError("Set EXPENSE_DB_USER and EXPENSE_DB_PASSWORD before launching.")
    try:
        port = int(os.environ.get("EXPENSE_DB_PORT", "3306"))
        if not 1 <= port <= 65535:
            raise ValueError
    except ValueError:
        raise ValueError("EXPENSE_DB_PORT must be a port number from 1 to 65535.") from None
    return {
        "host": os.environ.get("EXPENSE_DB_HOST", "127.0.0.1"),
        "port": port,
        "user": user,
        "password": password,
        "database": os.environ.get("EXPENSE_DB_NAME", "expense_tracker"),
        "connection_timeout": 5,
        "client_flags": [ClientFlag.FOUND_ROWS],
    }


class ExpenseStore:
    def __init__(self, config):
        self.config = config

    def _read(self, query):
        with mysql.connector.connect(**self.config) as connection:
            with connection.cursor() as cursor:
                cursor.execute(query)
                return cursor.fetchall()

    def _write(self, query, params=()):
        with mysql.connector.connect(**self.config) as connection:
            with connection.cursor() as cursor:
                cursor.execute(query, params)
                affected = cursor.rowcount, cursor.lastrowid
            connection.commit()
            return affected

    def list_expenses(self):
        rows = self._read("""
            SELECT ID, Date, Payee, Description, Category, Amount, ModeOfPayment
            FROM ExpenseTracker
            ORDER BY Date DESC, ID DESC
        """)
        return [
            (record_id, Expense(day, payee or "", description or "", category, amount, payment or ""))
            for record_id, day, payee, description, category, amount, payment in rows
        ]

    def add(self, expense):
        _, record_id = self._write("""
            INSERT INTO ExpenseTracker (Date, Payee, Description, Category, Amount, ModeOfPayment)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, expense.parameters())
        return record_id

    def update(self, record_id, expense):
        affected, _ = self._write("""
            UPDATE ExpenseTracker
            SET Date = %s, Payee = %s, Description = %s, Category = %s, Amount = %s, ModeOfPayment = %s
            WHERE ID = %s
        """, (*expense.parameters(), record_id))
        return affected == 1

    def delete(self, record_id):
        affected, _ = self._write("DELETE FROM ExpenseTracker WHERE ID = %s", (record_id,))
        return affected == 1

    def delete_all(self):
        affected, _ = self._write("DELETE FROM ExpenseTracker")
        return affected

    def category_totals(self):
        return self._read("""
            SELECT Category, SUM(Amount) AS Total
            FROM ExpenseTracker
            WHERE Amount IS NOT NULL
            GROUP BY Category
            ORDER BY Total DESC, Category
        """)
