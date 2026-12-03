"""Release 2: pandas analysis of a transactions CSV.

The source file is only ever read. Every row ends up in exactly one of two
DataFrames, `valid` or `invalid` (with a reason), so nothing is fixed or
dropped silently. All money totals are grouped by currency, so different
currencies are never added together.
"""
import warnings
from pathlib import Path

import pandas as pd

from budget_manager.models import Transaction, parse_category
from budget_manager.storage import FIELDNAMES
from budget_manager.validation import ValidationError, parse_month

FIRST_DATA_ROW = 2  # row 1 of the CSV is the header
VALID_COLUMNS = ["row", *FIELDNAMES, "month"]
INVALID_COLUMNS = ["row", *FIELDNAMES, "reason"]


class AnalysisError(Exception):
    """The file as a whole can't be analysed (missing, empty, wrong columns...)."""


# ---------------------------------------------------------------- loading

def load_csv(path):
    """Read the CSV as text, so pandas doesn't convert or guess any values."""
    path = Path(path)
    if not path.is_file():
        raise AnalysisError(f"File not found: {path}")
    try:
        with warnings.catch_warnings():
            # index_col=False: a row with an extra field must not silently turn
            # the id column into the index. Pandas warns instead -> treat as error.
            warnings.simplefilter("error", pd.errors.ParserWarning)
            raw = pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8-sig", index_col=False)
    except pd.errors.ParserWarning:
        raise AnalysisError(f"{path}: some rows have more fields than the header ({len(FIELDNAMES)} columns expected)")
    except pd.errors.EmptyDataError:
        raise AnalysisError(f"{path} is empty: expected a header line with {','.join(FIELDNAMES)}")
    except pd.errors.ParserError as exc:
        raise AnalysisError(f"{path} is not a valid CSV file: {str(exc).strip()}")
    raw.columns = raw.columns.str.strip()
    check_columns(raw)
    if raw.empty:
        raise AnalysisError(f"{path} has a header but no transactions")
    return raw[FIELDNAMES].fillna("").reset_index(drop=True)


def check_columns(raw):
    missing = [column for column in FIELDNAMES if column not in raw.columns]
    if missing:
        raise AnalysisError(
            f"Missing column(s): {', '.join(missing)}. Expected: {','.join(FIELDNAMES)}"
        )


# ---------------------------------------------------------------- validation

def validate(raw):
    """Split raw rows into (valid, invalid).

    Each row is checked with the same `Transaction` rules as Release 1. On top
    of that, every row whose id appears more than once is invalid: we can't
    tell which copy is the right one, so we don't pick one.
    """
    raw = raw.reset_index(drop=True)
    rows = pd.Series(raw.index + FIRST_DATA_ROW, index=raw.index)

    transactions, reasons = {}, pd.Series("", index=raw.index)
    for i, record in raw.iterrows():
        try:
            transactions[i] = Transaction(**record.to_dict())
        except ValidationError as exc:
            reasons[i] = str(exc)

    ids = raw["id"].str.strip()
    duplicated = ids.ne("") & ids.duplicated(keep=False)
    rows_per_id = rows[duplicated].astype(str).groupby(ids[duplicated]).agg(", ".join)
    duplicate_reason = ids[duplicated].map(lambda id_: f"duplicate id {id_!r} (rows {rows_per_id[id_]})")
    reasons[duplicated] = (reasons[duplicated] + "; " + duplicate_reason).str.lstrip("; ")

    is_invalid = reasons.ne("")
    invalid = raw[is_invalid].assign(row=rows[is_invalid], reason=reasons[is_invalid])[INVALID_COLUMNS]
    valid = _to_frame([(rows[i], t) for i, t in transactions.items() if not is_invalid[i]])
    return valid, invalid.reset_index(drop=True)


def _to_frame(numbered_transactions):
    """Typed DataFrame of valid transactions, plus a derived `month` column."""
    frame = pd.DataFrame(
        [
            {"row": row, "id": t.id, "date": t.date, "kind": str(t.kind),
             "category": str(t.category), "amount": t.amount, "currency": str(t.currency)}
            for row, t in numbered_transactions
        ],
        columns=VALID_COLUMNS[:-1],
    )
    frame["date"] = pd.to_datetime(frame["date"], format="%Y-%m-%d")
    frame["amount"] = frame["amount"].astype(float)
    frame["month"] = frame["date"].dt.to_period("M").astype(str)
    return frame


# ---------------------------------------------------------------- filtering

def filter_frame(valid, month=None, category=None):
    """Keep rows matching every filter given. None means 'any'."""
    mask = pd.Series(True, index=valid.index)
    if month is not None:
        mask &= valid["month"] == parse_month(month)
    if category is not None:
        mask &= valid["category"] == str(parse_category(category))
    return valid[mask]


# ---------------------------------------------------------------- summaries

def _income_expenses(valid, by):
    """Income, expenses and balance for each group in `by` (always incl. currency)."""
    columns = [*by, "income", "expenses", "balance"]
    if valid.empty:
        return pd.DataFrame(columns=columns)
    table = valid.pivot_table(index=by, columns="kind", values="amount", aggfunc="sum", fill_value=0.0)
    table = table.reindex(columns=["income", "expense"], fill_value=0.0)
    table.columns = ["income", "expenses"]
    table["balance"] = table["income"] - table["expenses"]
    return table.round(2).reset_index()[columns]


def overview(valid):
    """Per currency: number of transactions, total income, total expenses, balance."""
    if valid.empty:
        return pd.DataFrame(columns=["currency", "transactions", "income", "expenses", "balance"])
    counts = valid.groupby("currency").size().rename("transactions").reset_index()
    return counts.merge(_income_expenses(valid, ["currency"]), on="currency")


def monthly_summary(valid):
    """Per currency and year-month: income, expenses, balance."""
    return _income_expenses(valid, ["currency", "month"])


def expense_ranking(valid):
    """Total spending per category, highest first, within each currency."""
    expenses = valid[valid["kind"] == "expense"]
    ranking = (
        expenses.groupby(["currency", "category"], as_index=False)["amount"].sum()
        .rename(columns={"amount": "total_expenses"})
    )
    return ranking.sort_values(
        ["currency", "total_expenses", "category"], ascending=[True, False, True], ignore_index=True,
    )[["currency", "category", "total_expenses"]]


def category_percentages(valid):
    """Expense ranking plus each category's share of its currency's total expenses.

    Denominator: total expenses in the same currency (`currency_total_expenses`).
    A currency with no expenses gets one row with share NaN, shown as N/A.
    """
    ranking = expense_ranking(valid)
    denominators = ranking.groupby("currency")["total_expenses"].sum()
    ranking["currency_total_expenses"] = ranking["currency"].map(denominators)
    ranking["share_of_expenses_pct"] = ranking["total_expenses"] / ranking["currency_total_expenses"] * 100

    no_expenses = sorted(set(valid["currency"]) - set(denominators.index))
    if no_expenses:
        empty_rows = pd.DataFrame({
            "currency": no_expenses, "category": "(no expenses)", "total_expenses": 0.0,
            "currency_total_expenses": 0.0, "share_of_expenses_pct": float("nan"),
        })
        ranking = pd.concat([ranking, empty_rows] if not ranking.empty else [empty_rows], ignore_index=True)
        ranking = ranking.sort_values("currency", kind="stable", ignore_index=True)
    return ranking.round(2)


# ---------------------------------------------------------------- export

REPORTS = {
    "monthly_summary.csv": monthly_summary,
    "category_ranking.csv": category_percentages,
}


def export_reports(valid, invalid, out_dir, source):
    """Write the reports as CSV files into out_dir. Never overwrites `source`."""
    out_dir = Path(out_dir)
    frames = {name: build(valid) for name, build in REPORTS.items()}
    frames["invalid_rows.csv"] = invalid
    source = Path(source).resolve()
    for name in frames:
        if (out_dir / name).resolve() == source:
            raise AnalysisError(f"Refusing to overwrite the input file {source}; choose another --out folder")
    out_dir.mkdir(parents=True, exist_ok=True)
    written = []
    for name, frame in frames.items():
        path = out_dir / name
        frame.to_csv(path, index=False, na_rep="N/A", float_format="%.2f")
        written.append(path)
    return written
