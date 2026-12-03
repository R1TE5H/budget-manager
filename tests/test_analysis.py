import math
from pathlib import Path

import pandas as pd
import pytest

from budget_manager import analysis
from budget_manager.analysis import AnalysisError
from budget_manager.cli import main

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


def load(tmp_path, text):
    path = tmp_path / "t.csv"
    path.write_text(text)
    return analysis.validate(analysis.load_csv(path))


def rows(frame):
    """DataFrame -> list of plain tuples, easy to compare with expected values."""
    return [tuple(row) for row in frame.itertuples(index=False)]


def test_overview_and_monthly_summary(tmp_path):
    valid, _ = load(tmp_path, SMALL)
    assert rows(analysis.overview(valid)) == [
        ("EUR", 5, 2000.0, 1000.0, 1000.0),
        ("USD", 2, 300.0, 20.0, 280.0),
    ]
    assert rows(analysis.monthly_summary(valid)) == [
        ("EUR", "2026-09", 1000.0, 750.0, 250.0),
        ("EUR", "2026-10", 1000.0, 250.0, 750.0),
        ("USD", "2026-10", 300.0, 20.0, 280.0),
    ]


def test_category_ranking_and_percentages(tmp_path):
    valid, _ = load(tmp_path, SMALL)
    # denominator = total expenses in the same currency (EUR 1000, USD 20)
    assert rows(analysis.category_percentages(valid)) == [
        ("EUR", "housing", 600.0, 1000.0, 60.0),
        ("EUR", "food", 400.0, 1000.0, 40.0),
        ("USD", "subscriptions", 20.0, 20.0, 100.0),
    ]


def test_filter_by_month_and_category(tmp_path):
    valid, _ = load(tmp_path, SMALL)
    assert list(analysis.filter_frame(valid, month="2026-10", category="food")["id"]) == ["a5"]
    assert list(analysis.filter_frame(valid, category="food")["id"]) == ["a3", "a5"]


def test_zero_expenses_gives_na(tmp_path):
    valid, _ = load(tmp_path, HEADER + "b1,2026-09-01,income,salary,100.00,EUR\n")
    row = analysis.category_percentages(valid).iloc[0]
    assert row["currency_total_expenses"] == 0.0
    assert math.isnan(row["share_of_expenses_pct"])


def test_invalid_rows_are_reported():
    valid, invalid = analysis.validate(analysis.load_csv(DATA / "invalid_transactions.csv"))
    assert list(valid["id"]) == ["inv-01", "inv-03"]
    assert len(invalid) == 15
    reasons = dict(zip(invalid["row"], invalid["reason"]))
    assert reasons[3] == "duplicate id 'inv-02' (rows 3, 5)"
    assert reasons[5] == "duplicate id 'inv-02' (rows 3, 5)"
    assert reasons[6] == "date must be a real date in YYYY-MM-DD format (got '2026-02-30')"
    assert reasons[7] == "amount must be > 0 (got '-12.00')"


@pytest.mark.parametrize("content, message", [
    (None, "File not found"),
    ("", "is empty"),
    ("id,date,kind,amount\n1,2026-09-01,income,5\n", "Missing column(s): category, currency"),
])
def test_file_problems_have_clear_messages(tmp_path, content, message):
    path = tmp_path / "t.csv"
    if content is not None:
        path.write_text(content)
    with pytest.raises(AnalysisError) as exc:
        analysis.load_csv(path)
    assert message in str(exc.value)


def test_export_read_back(tmp_path):
    source = tmp_path / "t.csv"
    source.write_text(SMALL)
    valid, invalid = analysis.validate(analysis.load_csv(source))

    analysis.export_reports(valid, invalid, tmp_path / "reports", source)

    monthly = pd.read_csv(tmp_path / "reports" / "monthly_summary.csv", dtype={"month": str})
    pd.testing.assert_frame_equal(monthly, analysis.monthly_summary(valid), check_dtype=False)
    ranking = pd.read_csv(tmp_path / "reports" / "category_ranking.csv")
    assert ranking["share_of_expenses_pct"].tolist() == [60.0, 40.0, 100.0]
    assert source.read_text() == SMALL


def test_cli_analyse_with_filter(tmp_path, capsys):
    source = tmp_path / "t.csv"
    source.write_text(SMALL)
    assert main(["analyse", str(source), "--month", "2026-10", "--category", "food"]) == 0
    assert "Filter: month=2026-10, category=food -> 1 transaction(s)" in capsys.readouterr().out
