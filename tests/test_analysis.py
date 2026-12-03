import math
from pathlib import Path

import pandas as pd
import pytest

from budget_manager import analysis
from budget_manager.analysis import AnalysisError
from budget_manager.cli import main
from budget_manager.validation import ValidationError

DATA = Path(__file__).parent.parent / "data"
HEADER = "id,date,kind,category,amount,currency\n"

# Small dataset with totals worked out by hand:
#   EUR  2026-09: income 1000, expenses 600 + 150 = 750, balance 250
#   EUR  2026-10: income 1000, expenses 250,             balance 750
#   USD  2026-10: income 300,  expenses 20,              balance 280
#   EUR expenses by category: housing 600 (60%), food 150 + 250 = 400 (40%) of 1000
SMALL = HEADER + (
    "a1,2026-09-01,income,salary,1000.00,EUR\n"
    "a2,2026-09-02,expense,housing,600.00,EUR\n"
    "a3,2026-09-03,expense,food,150.00,EUR\n"
    "a4,2026-10-01,income,salary,1000.00,EUR\n"
    "a5,2026-10-05,expense,food,250.00,EUR\n"
    "a6,2026-10-06,expense,subscriptions,20.00,USD\n"
    "a7,2026-10-07,income,freelance,300.00,USD\n"
)


def load(tmp_path, text, name="t.csv"):
    path = tmp_path / name
    path.write_text(text)
    return analysis.validate(analysis.load_csv(path))


def rows(frame):
    """DataFrame -> list of plain tuples, easy to compare with expected values."""
    return [tuple(row) for row in frame.itertuples(index=False)]


# ---------------------------------------------------------------- normal summary

def test_overview_keeps_currencies_separate(tmp_path):
    valid, invalid = load(tmp_path, SMALL)
    assert invalid.empty
    assert rows(analysis.overview(valid)) == [
        ("EUR", 5, 2000.0, 1000.0, 1000.0),
        ("USD", 2, 300.0, 20.0, 280.0),
    ]


def test_monthly_summary(tmp_path):
    valid, _ = load(tmp_path, SMALL)
    assert list(analysis.monthly_summary(valid).columns) == ["currency", "month", "income", "expenses", "balance"]
    assert rows(analysis.monthly_summary(valid)) == [
        ("EUR", "2026-09", 1000.0, 750.0, 250.0),
        ("EUR", "2026-10", 1000.0, 250.0, 750.0),
        ("USD", "2026-10", 300.0, 20.0, 280.0),
    ]


def test_expense_ranking_and_percentages(tmp_path):
    valid, _ = load(tmp_path, SMALL)
    assert rows(analysis.expense_ranking(valid)) == [
        ("EUR", "housing", 600.0),
        ("EUR", "food", 400.0),
        ("USD", "subscriptions", 20.0),
    ]
    # denominator = total expenses in the same currency (EUR 1000, USD 20)
    assert rows(analysis.category_percentages(valid)) == [
        ("EUR", "housing", 600.0, 1000.0, 60.0),
        ("EUR", "food", 400.0, 1000.0, 40.0),
        ("USD", "subscriptions", 20.0, 20.0, 100.0),
    ]


def test_sample_file_is_fully_valid_and_spans_two_months():
    valid, invalid = analysis.validate(analysis.load_csv(DATA / "sample_transactions.csv"))
    assert (len(valid), len(invalid)) == (34, 0)
    assert sorted(valid["month"].unique()) == ["2026-09", "2026-10"]
    eur = analysis.overview(valid).set_index("currency").loc["EUR"]
    assert (eur["income"], eur["expenses"], eur["balance"]) == (6500.0, 3536.65, 2963.35)


# ---------------------------------------------------------------- filter

def test_filter_by_month_and_category(tmp_path):
    valid, _ = load(tmp_path, SMALL)
    assert list(analysis.filter_frame(valid, month="2026-10", category="food")["id"]) == ["a5"]
    assert list(analysis.filter_frame(valid, category="FOOD")["id"]) == ["a3", "a5"]
    assert list(analysis.filter_frame(valid, month="2026-09")["id"]) == ["a1", "a2", "a3"]
    assert analysis.filter_frame(valid, month="2026-11").empty


def test_bad_filter_values_are_rejected(tmp_path):
    valid, _ = load(tmp_path, SMALL)
    with pytest.raises(ValidationError, match="month must use YYYY-MM format"):
        analysis.filter_frame(valid, month="2026-13")
    with pytest.raises(ValidationError, match="got 'pets'"):
        analysis.filter_frame(valid, category="pets")


# ---------------------------------------------------------------- boundary cases

def test_zero_expenses_gives_na_not_division_by_zero(tmp_path):
    valid, _ = load(tmp_path, HEADER + "b1,2026-09-01,income,salary,100.00,EUR\n")
    result = analysis.category_percentages(valid)
    assert len(result) == 1
    row = result.iloc[0]
    assert (row["currency"], row["total_expenses"], row["currency_total_expenses"]) == ("EUR", 0.0, 0.0)
    assert math.isnan(row["share_of_expenses_pct"])


def test_smallest_amount_and_leap_days(tmp_path):
    valid, invalid = load(tmp_path, HEADER + (
        "c1,2024-02-29,expense,food,0.01,EUR\n"   # leap year: valid
        "c2,2025-02-29,expense,food,1.00,EUR\n"   # not a leap year: invalid
    ))
    assert list(valid["id"]) == ["c1"]
    assert valid["amount"].tolist() == [0.01]
    assert list(invalid["id"]) == ["c2"]


def test_month_boundary_goes_to_the_right_month(tmp_path):
    valid, _ = load(tmp_path, HEADER + (
        "d1,2026-09-30,expense,food,10.00,EUR\n"
        "d2,2026-10-01,expense,food,5.00,EUR\n"
    ))
    assert rows(analysis.monthly_summary(valid)) == [
        ("EUR", "2026-09", 0.0, 10.0, -10.0),
        ("EUR", "2026-10", 0.0, 5.0, -5.0),
    ]


# ---------------------------------------------------------------- invalid data

def test_invalid_sample_rows_and_reasons():
    source = DATA / "invalid_transactions.csv"
    before = source.read_bytes()
    valid, invalid = analysis.validate(analysis.load_csv(source))

    assert list(valid["id"]) == ["inv-01", "inv-03"]
    assert len(invalid) == 15
    reasons = dict(zip(invalid["row"], invalid["reason"]))
    assert reasons[3] == "duplicate id 'inv-02' (rows 3, 5)"
    assert reasons[5] == "duplicate id 'inv-02' (rows 3, 5)"
    assert reasons[6] == "date must be a real date in YYYY-MM-DD format (got '2026-02-30')"
    assert reasons[7] == "amount must be > 0 (got '-12.00')"
    assert reasons[9] == "amount must be a finite number (got 'inf')"
    assert reasons[14] == "id is required"
    # invalid rows keep their original text, nothing is "fixed"
    assert invalid.set_index("row").loc[8, "amount"] == "abc"
    assert source.read_bytes() == before


def test_duplicate_that_is_also_invalid_lists_both_reasons(tmp_path):
    _, invalid = load(tmp_path, HEADER + (
        "x1,2026-09-01,expense,food,-1,EUR\n"
        "x1,2026-09-02,expense,food,2.00,EUR\n"
    ))
    assert list(invalid["reason"]) == [
        "amount must be > 0 (got '-1'); duplicate id 'x1' (rows 2, 3)",
        "duplicate id 'x1' (rows 2, 3)",
    ]


@pytest.mark.parametrize("content, message", [
    (None, "File not found"),
    ("", "is empty"),
    (HEADER, "has a header but no transactions"),
    ("id,date,kind,amount\n1,2026-09-01,income,5\n", "Missing column(s): category, currency"),
    (HEADER + "1,2026-09-01,income,salary,5,EUR,extra\n", "more fields than the header"),
])
def test_file_level_problems_have_clear_messages(tmp_path, content, message):
    path = tmp_path / "t.csv"
    if content is not None:
        path.write_text(content)
    with pytest.raises(AnalysisError) as exc:
        analysis.load_csv(path)
    assert message in str(exc.value)


# ---------------------------------------------------------------- export

def test_export_read_back(tmp_path):
    source = tmp_path / "t.csv"
    source.write_text(SMALL)
    valid, invalid = analysis.validate(analysis.load_csv(source))

    written = analysis.export_reports(valid, invalid, tmp_path / "reports", source)

    assert [p.name for p in written] == ["monthly_summary.csv", "category_ranking.csv", "invalid_rows.csv"]
    monthly = pd.read_csv(tmp_path / "reports" / "monthly_summary.csv", dtype={"month": str})
    pd.testing.assert_frame_equal(monthly, analysis.monthly_summary(valid), check_dtype=False)
    ranking = pd.read_csv(tmp_path / "reports" / "category_ranking.csv")
    assert list(ranking.columns) == [
        "currency", "category", "total_expenses", "currency_total_expenses", "share_of_expenses_pct",
    ]
    assert ranking["share_of_expenses_pct"].tolist() == [60.0, 40.0, 100.0]
    assert source.read_text() == SMALL


def test_export_writes_na_for_zero_expenses(tmp_path):
    source = tmp_path / "t.csv"
    source.write_text(HEADER + "b1,2026-09-01,income,salary,100.00,EUR\n")
    valid, invalid = analysis.validate(analysis.load_csv(source))
    analysis.export_reports(valid, invalid, tmp_path / "out", source)
    assert (tmp_path / "out" / "category_ranking.csv").read_text().splitlines()[1] == \
        "EUR,(no expenses),0.00,0.00,N/A"


def test_export_refuses_to_overwrite_source(tmp_path):
    source = tmp_path / "monthly_summary.csv"
    source.write_text(SMALL)
    valid, invalid = analysis.validate(analysis.load_csv(source))
    with pytest.raises(AnalysisError, match="Refusing to overwrite"):
        analysis.export_reports(valid, invalid, tmp_path, source)
    assert source.read_text() == SMALL


# ---------------------------------------------------------------- CLI

def test_cli_analyse_with_filter(tmp_path, capsys):
    source = tmp_path / "t.csv"
    source.write_text(SMALL)
    assert main(["analyse", str(source), "--month", "2026-10", "--category", "food"]) == 0
    out = capsys.readouterr().out
    assert "Filter: month=2026-10, category=food -> 1 transaction(s)" in out
    assert "a5" in out and "a3" not in out


def test_cli_reports_invalid_rows_and_exports(tmp_path, capsys):
    out_dir = tmp_path / "reports"
    assert main(["export", str(DATA / "invalid_transactions.csv"), "--out", str(out_dir)]) == 0
    captured = capsys.readouterr()
    assert "17 row(s), 2 valid, 15 invalid" in captured.out
    assert "Invalid row 3 (id 'inv-02'): duplicate id 'inv-02' (rows 3, 5)" in captured.err
    assert len(pd.read_csv(out_dir / "invalid_rows.csv")) == 15


def test_cli_missing_file(capsys):
    assert main(["analyse", "does/not/exist.csv"]) == 1
    assert capsys.readouterr().err == "Error: File not found: does/not/exist.csv\n"
