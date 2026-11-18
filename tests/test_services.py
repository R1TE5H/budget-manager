import pytest

from budget_manager.models import Currency, Kind, Transaction
from budget_manager.services import Budget, BudgetError, filter_transactions, summarize


def make(**fields):
    defaults = dict(date="2026-09-04", kind="expense", category="food", amount="10", currency="EUR")
    return Transaction(**(defaults | fields))


def test_summary_per_currency():
    report = summarize([
        make(kind="income", category="salary", amount="3200"),
        make(category="housing", amount="1150"),
        make(category="food", amount="18.50"),
        make(kind="income", category="freelance", amount="450", currency="USD"),
    ])
    assert report[Currency.EUR]["balance"] == 2031.5
    assert report[Currency.EUR]["by_category"] == {"housing": 1150.0, "food": 18.5}
    assert report[Currency.USD]["balance"] == 450.0


def test_filters_combine():
    sept, october = make(date="2026-09-30"), make(date="2026-10-01")
    usd = make(date="2026-09-01", currency="USD")
    assert filter_transactions([sept, october, usd], month="2026-09") == [sept, usd]
    assert filter_transactions([sept, october, usd], month="2026-09", currency=Currency.USD) == [usd]
    assert filter_transactions([sept], kind=Kind.INCOME) == []


def test_add_is_saved_to_file(tmp_path):
    path = tmp_path / "t.csv"
    t = make()
    Budget(path).add(t)
    assert Budget(path).transactions == [t]


def test_undo_after_restart_removes_last_row(tmp_path):
    path = tmp_path / "t.csv"
    first, second = make(), make()
    Budget(path).add(first)
    Budget(path).add(second)
    assert Budget(path).undo() == second   # new Budget = fresh start, as after a crash
    assert Budget(path).transactions == [first]


def test_undo_with_nothing_to_undo(tmp_path):
    with pytest.raises(BudgetError, match="Nothing to undo"):
        Budget(tmp_path / "t.csv").undo()


def test_file_with_invalid_rows_is_not_overwritten(tmp_path):
    path = tmp_path / "t.csv"
    path.write_text("id,date,kind,category,amount,currency\nT001,2026-09-04,expense,food,-1,EUR\n")
    with pytest.raises(BudgetError, match="1 invalid row"):
        Budget(path).add(make())
    assert "-1" in path.read_text()
