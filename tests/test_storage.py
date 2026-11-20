from pathlib import Path

import pytest

from budget_manager.models import Transaction
from budget_manager.storage import load_transactions, save_transactions
from budget_manager.validation import ValidationError

DATA = Path(__file__).parent.parent / "data"
HEADER = "id,date,kind,category,amount,currency\n"


def test_save_then_load_round_trip(tmp_path):
    path = tmp_path / "t.csv"
    original = [
        Transaction(id="T001", date="2026-09-04", kind="expense", category="food", amount="18.50", currency="EUR"),
        Transaction(id="T002", date="2026-09-05", kind="income", category="salary", amount="3200", currency="USD"),
    ]
    save_transactions(path, original)
    assert load_transactions(path) == (original, [])


def test_missing_file_is_empty(tmp_path):
    assert load_transactions(tmp_path / "nope.csv") == ([], [])


def test_bad_rows_reported_with_line_numbers(tmp_path):
    path = tmp_path / "t.csv"
    path.write_text(HEADER + "T001,2026-09-04,expense,food,1,EUR\nT002,2026-09-05,expense,food,-3,EUR\nT001,2026-09-06,expense,food,2,EUR\n")
    transactions, errors = load_transactions(path)
    assert [t.id for t in transactions] == ["T001"]
    assert errors == ["Row 3: amount must be > 0 (got '-3')", "Row 4: duplicate id 'T001'"]


def test_wrong_header_rejected(tmp_path):
    path = tmp_path / "t.csv"
    path.write_text("id,date,kind,category,amount\n")
    with pytest.raises(ValidationError, match="header must be"):
        load_transactions(path)


def test_sample_files():
    assert len(load_transactions(DATA / "sample_transactions.csv")[0]) == 20
    valid, errors = load_transactions(DATA / "import_example.csv")
    assert (len(valid), len(errors)) == (2, 11)
