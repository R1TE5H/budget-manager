# Budget Manager — Release 2

A command-line budget manager. It stores transactions in a CSV file,
validates every input before saving it, and analyses the data with pandas.

## Commit to be Graded
`be1e233ac1d5a598543f29b86cad0b34af4f84fd` is the commit containing the changes for `pandas`.

## Setup

Requires Python 3.12+ and [uv](https://docs.astral.sh/uv/).

```bash
uv sync
```

Without uv, run `python3 -m venv .venv && source .venv/bin/activate && pip install -e . pytest`,
then leave out the `uv run` prefix below.

## Usage

```bash
uv run budget-manager add --kind expense --category food --amount 18.50 --date 2026-09-04
uv run budget-manager list --month 2026-09 --category food   # filters are optional
uv run budget-manager report --month 2026-09                 # totals per currency
uv run budget-manager undo                                   # remove the last added transaction
uv run budget-manager import data/import_example.csv         # import valid rows from another CSV
uv run budget-manager analyse data/sample_transactions.csv   # pandas analysis of a file
uv run budget-manager analyse data/sample_transactions.csv --month 2026-10 --category food   # filters are optional
uv run budget-manager export data/sample_transactions.csv --out reports   # write the reports as CSV
```

- `--date` defaults to today and `--currency` defaults to EUR.
- `list` filters: `--month`, `--category`, `--kind`, `--currency`.
- The database is `data/sample_transactions.csv` (34 example rows). Use `--file PATH` before the command to pick another file.
- `analyse` and `export` only read the file. Invalid rows are listed with a reason and left out. Every row with a duplicate id is invalid.
- `export` writes `monthly_summary.csv`, `category_ranking.csv` and `invalid_rows.csv`.
- Totals are per currency. Category share = category total / total expenses in that currency (`N/A` if there are none).
- Exit codes: `0` success, `1` invalid input (nothing is saved), `2` wrong usage.

## Example

```text
$ uv run budget-manager add --kind expense --category food --amount -3
Error: amount must be > 0 (got '-3')

$ uv run budget-manager analyse data/sample_transactions.csv
data/sample_transactions.csv: 34 row(s), 34 valid, 0 invalid

== Overview (per currency) ==
currency  transactions  income  expenses  balance
     EUR            25 6500.00   3536.65  2963.35
     ...

$ uv run budget-manager analyse data/invalid_transactions.csv
Invalid row 3 (id 'inv-02'): duplicate id 'inv-02' (rows 3, 5)
Invalid row 6 (id 'inv-05'): date must be a real date in YYYY-MM-DD format (got '2026-02-30')
...
```

## Data rules

CSV columns: `id,date,kind,category,amount,currency`. All columns are required.

| Field | Rule |
|---|---|
| `id` | required and unique (generated automatically) |
| `date` | a real date in `YYYY-MM-DD` format |
| `kind` | `income` or `expense` |
| `category` | income: salary, freelance, investments, gift, other. expense: food, groceries, shopping, housing, utilities, transport, healthcare, entertainment, subscriptions, travel, education, other |
| `amount` | a finite number greater than 0, with at most 2 decimals |
| `currency` | USD, EUR, JPY, CHF, CAD |

Input is case-insensitive. `data/import_example.csv` and `data/invalid_transactions.csv`
have invalid rows, so you can see how validation works.

## Findings

- Housing is 65.03% of EUR expenses (2300.00 of 3536.65).
- The EUR balance went from 1329.55 in September to 1633.80 in October.
- Limitation: the sample is small and made up, and CAD, CHF and JPY have one transaction each.

## Test

```bash
uv run pytest
```

## Known limitations

- No currency conversion. Reports show one total per currency.
- If the database has invalid rows, `add`, `undo` and `import` refuse to save until you fix the file.
- `undo` removes the most recently added row without asking first. There is no redo.
- You can't edit or delete arbitrary transactions, and there are no budgets.
- Amounts are stored as floats and rounded to 2 decimals.
