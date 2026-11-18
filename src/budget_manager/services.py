from pathlib import Path

from budget_manager.models import Kind
from budget_manager.storage import load_transactions, save_transactions


class BudgetError(Exception):
    pass


class Budget:
    """The transactions in one CSV file. Every change is saved immediately."""

    def __init__(self, path):
        self.path = path
        self.transactions, self.errors = load_transactions(path)

    def save(self, transactions):
        # Saving rewrites the file from valid rows only, so refuse if any rows
        # were invalid -- otherwise they would be silently deleted.
        if self.errors:
            raise BudgetError(f"{self.path} has {len(self.errors)} invalid row(s); fix them before making changes")
        save_transactions(self.path, transactions)
        self.transactions = transactions

    def add(self, transaction):
        self.save(self.transactions + [transaction])

    def undo(self):
        """Remove the last row in the file. Works the same after a restart."""
        if not self.transactions:
            raise BudgetError("Nothing to undo")
        last = self.transactions[-1]
        self.save(self.transactions[:-1])
        return last

    def import_file(self, source):
        """Add the valid rows of another CSV. Returns (imported, errors)."""
        if not Path(source).exists():
            raise BudgetError(f"{source} does not exist")
        incoming, errors = load_transactions(source)
        existing_ids = {t.id for t in self.transactions}
        new = [t for t in incoming if t.id not in existing_ids]
        errors += [f"id {t.id!r} already exists" for t in incoming if t.id in existing_ids]
        self.save(self.transactions + new)
        return new, errors


def filter_transactions(transactions, month=None, kind=None, category=None, currency=None):
    """Keep transactions matching every filter given. None means 'any'."""
    return [
        t for t in transactions
        if (month is None or t.date.startswith(month))
        and (kind is None or t.kind == kind)
        and (category is None or t.category == category)
        and (currency is None or t.currency == currency)
    ]


def summarize(transactions):
    """Totals per currency -- EUR and USD are never added together."""
    report = {}
    for t in transactions:
        totals = report.setdefault(t.currency, {"income": 0.0, "expenses": 0.0, "by_category": {}})
        if t.kind == Kind.INCOME:
            totals["income"] += t.amount
        else:
            totals["expenses"] += t.amount
            totals["by_category"][t.category] = totals["by_category"].get(t.category, 0.0) + t.amount
    for totals in report.values():
        totals["balance"] = totals["income"] - totals["expenses"]
    return report
