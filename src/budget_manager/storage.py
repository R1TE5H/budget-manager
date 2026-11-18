import csv
from dataclasses import asdict
from pathlib import Path

from budget_manager.models import Transaction
from budget_manager.validation import ValidationError

FIELDNAMES = ["id", "date", "kind", "category", "amount", "currency"]


def load_transactions(path):
    """Return (valid transactions, error messages). Errors look like
    "Row 4: amount must be > 0 (got '-5')", where 4 is the line in the file."""
    path = Path(path)
    transactions, errors = [], []
    if not path.exists():
        return transactions, errors

    with open(path, mode='r', newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != FIELDNAMES:
            raise ValidationError(f"{path}: header must be {','.join(FIELDNAMES)}")
        seen_ids = set()
        for row in reader:
            if None in row:
                errors.append(f"Row {reader.line_num}: too many columns")
                continue
            try:
                transaction = Transaction(**row)
            except ValidationError as exc:
                errors.append(f"Row {reader.line_num}: {exc}")
                continue
            if transaction.id in seen_ids:
                errors.append(f"Row {reader.line_num}: duplicate id {transaction.id!r}")
                continue
            seen_ids.add(transaction.id)
            transactions.append(transaction)
    return transactions, errors


def save_transactions(path, transactions):
    """Write to a temp file first, then swap it in, so a crash never leaves a half-written file."""
    path = Path(path)
    temp = path.with_suffix(".tmp")
    with open(temp, mode="w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDNAMES, lineterminator="\n")
        writer.writeheader()
        for t in transactions:
            writer.writerow({**asdict(t), "amount": f"{t.amount:.2f}"})
    temp.replace(path)
