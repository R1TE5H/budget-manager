import pytest

from budget_manager.models import Category, Currency, Kind, Transaction
from budget_manager.validation import ValidationError, parse_amount, parse_date


def test_valid_transaction():
    t = Transaction(date="2026-09-04", kind="Expense", category="FOOD", amount="18.50", currency="eur")
    assert (t.date, t.kind, t.category, t.amount, t.currency) == (
        "2026-09-04", Kind.EXPENSE, Category.FOOD, 18.5, Currency.EUR,
    )


def test_smallest_amount_accepted():
    assert parse_amount("0.01") == 0.01


@pytest.mark.parametrize("raw, message", [
    ("0", "amount must be > 0 (got '0')"),
    ("-5", "amount must be > 0 (got '-5')"),
    ("18.555", "amount must have at most 2 decimal places (got '18.555')"),
    ("abc", "amount must be a number like 18.50 (got 'abc')"),
    ("", "amount is required"),
])
def test_bad_amounts(raw, message):
    with pytest.raises(ValidationError) as exc:
        parse_amount(raw)
    assert str(exc.value) == message


def test_impossible_date_rejected():
    with pytest.raises(ValidationError, match="date must be a real date"):
        parse_date("2026-02-30")


def test_leap_day_accepted():
    assert parse_date("2028-02-29") == "2028-02-29"


def test_unknown_category_rejected():
    with pytest.raises(ValidationError, match="got 'pets'"):
        Transaction(date="2026-09-04", kind="expense", category="pets", amount="5", currency="EUR")


def test_income_category_not_allowed_for_expense():
    with pytest.raises(ValidationError, match="expense category must be one of"):
        Transaction(date="2026-09-04", kind="expense", category="salary", amount="5", currency="EUR")


@pytest.mark.parametrize("raw", ["inf", "-inf", "nan"])
def test_non_finite_amounts_rejected(raw):
    with pytest.raises(ValidationError, match="amount must be a finite number"):
        parse_amount(raw)


def test_empty_id_rejected():
    with pytest.raises(ValidationError, match="id is required"):
        Transaction(id=" ", date="2026-09-04", kind="expense", category="food", amount="5", currency="EUR")
