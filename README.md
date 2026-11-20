# Budget Manager — Release 1

A command-line budget manager. It stores transactions in a CSV file and
validates every input before saving it.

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
```

- `--date` defaults to today and `--currency` defaults to EUR.
- `list` filters: `--month`, `--category`, `--kind`, `--currency`.
- The database is `data/sample_transactions.csv` (20 example rows). Use `--file PATH` before the command to pick another file.
- Exit codes: `0` success, `1` invalid input (nothing is saved), `2` wrong usage.

Run `uv run budget-manager --help` to see all options.

## Example

```text
$ uv run budget-manager add --kind expense --category food --amount -3
Error: amount must be > 0 (got '-3')

$ uv run budget-manager add --kind expense --category food --amount 18.50 --date 2026-09-21
Added: 2026-09-21  expense  food                18.50 EUR  b3890134-…

$ uv run budget-manager report --month 2026-09
[EUR]
  Income:      3300.00
  Expenses:    1988.95
  Balance:     1311.05
    housing           1150.00
    ...

$ uv run budget-manager undo
Removed: 2026-09-21  expense  food                18.50 EUR  b3890134-…

$ uv run budget-manager import data/import_example.csv
Skipped Row 3: amount must be > 0 (got '-12.00')
Skipped Row 4: amount must be > 0 (got '0')
...
Imported 1 transaction(s), skipped 12
```

## Data rules

CSV columns: `id,date,kind,category,amount,currency`. All columns are required.

| Field | Rule |
|---|---|
| `id` | unique (generated automatically) |
| `date` | a real date in `YYYY-MM-DD` format |
| `kind` | `income` or `expense` |
| `category` | income: salary, freelance, investments, gift, other. expense: food, groceries, shopping, housing, utilities, transport, healthcare, entertainment, subscriptions, travel, education, other |
| `amount` | greater than 0, with at most 2 decimals |
| `currency` | USD, EUR, JPY, CHF, CAD |

Input is case-insensitive. `data/import_example.csv` has 1 valid row and 12
invalid ones, so you can see how validation works.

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
