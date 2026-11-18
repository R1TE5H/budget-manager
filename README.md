# Budget Manager — Release 1

A command-line budget manager. Each run does one thing: add a transaction,
list, report, undo, or import. A CSV file acts as the database, and every input
is validated before it is saved.

## Setup

Requires Python 3.12+ and [uv](https://docs.astral.sh/uv/).

```bash
uv sync
```

<details><summary>Without uv</summary>

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -e . pytest
```
Then drop the `uv run` prefix from the commands below.
</details>

## Run

```bash
uv run budget-manager --help
uv run budget-manager add --kind expense --category food --amount 18.50 --date 2026-09-04
uv run budget-manager add --kind income --category salary --amount 3200 --currency USD  # date defaults to today, currency to EUR
uv run budget-manager list                                       # everything
uv run budget-manager list --currency EUR --kind expense          # filters can be combined
uv run budget-manager list --month 2026-09 --category food
uv run budget-manager report                                     # income / expenses / balance per currency
uv run budget-manager report --month 2026-09
uv run budget-manager undo                                       # remove the most recently added transaction
uv run budget-manager import data/import_example.csv             # load valid rows from another CSV
```

The database is `data/sample_transactions.csv`, which starts with 20 example
transactions, so `list` and `report` show results immediately. `add`, `undo` and
`import` modify that file. Run commands from the project root, or pass
`--file PATH` (before the command) to use a different database file.

Exit codes: `0` success, `1` input rejected (message on stderr, nothing saved),
`2` wrong command usage.

## Example

```text
$ uv run budget-manager add --kind expense --category pets --amount 3
Error: expense category must be one of: food, groceries, ..., other (got 'pets')

$ uv run budget-manager add --kind expense --category food --amount -3
Error: amount must be > 0 (got '-3')

$ uv run budget-manager add --kind expense --category food --amount 18.50 --date 2026-09-21
Added: 2026-09-21  expense  food                18.50 EUR  85cd64a9-…

$ uv run budget-manager report --month 2026-09
[EUR]
  Income:      3300.00
  Expenses:    1988.95
  Balance:     1311.05
    housing           1150.00
    ...

$ uv run budget-manager undo
Removed: 2026-09-21  expense  food                18.50 EUR  85cd64a9-…

$ uv run budget-manager import data/import_example.csv
Skipped Row 3: amount must be > 0 (got '-12.00')
Skipped Row 6: date must be a real date in YYYY-MM-DD format (got '2026-02-30')
...
Imported 1 transaction(s), skipped 12
```

## Data format and rules

`id,date,kind,category,amount,currency`. Every column is required on every row.

| Field | Rule |
|---|---|
| `id` | unique in the file (generated automatically when you `add`) |
| `date` | `YYYY-MM-DD` and a real calendar date (`2026-02-30` rejected) |
| `kind` | `income` or `expense` |
| `category` | income: salary, freelance, investments, gift, other. expense: food, groceries, shopping, housing, utilities, transport, healthcare, entertainment, subscriptions, travel, education, other. Unknown categories, or a category used with the wrong kind (e.g. an expense filed as `salary`), are rejected. |
| `amount` | number > 0 with at most 2 decimals, e.g. `18.50` (`18,50` is rejected) |
| `currency` | USD, EUR, JPY, CHF, CAD |

Input is case-insensitive (`Food`, `eur` are fine). The first invalid field is reported.

Sample data:
- `data/sample_transactions.csv` is the database: 20 valid transactions in 5 currencies.
- `data/import_example.csv` is used to demonstrate validation: 1 valid row and 12 rows that each break one
  rule above (negative, zero, missing, malformed and 3-decimal amounts; unknown category; category
  that doesn't match its kind; impossible date; unknown kind and currency; duplicate id in the file;
  id already in the database).

## Test

```bash
uv run pytest
```

28 tests cover normal cases, boundaries (amount `0.01` / `0` / 3 decimals, leap
day vs. `2026-02-30`), malformed CSV rows, save → load round-trips, undo after a
restart, and the full add → list → report → undo journey through the CLI.

## Known limitations

- **No currency conversion.** Reports show one block per currency. Totals are never mixed.
- **A database file with invalid rows (e.g. after a hand edit) is read-only**: `list` and `report` still work, but `add`, `undo` and `import` refuse to save. Saving would rewrite the file from valid rows only and silently delete the bad ones, so you must fix the CSV by hand first.
- **`undo` does not ask for confirmation.** It prints what it removed.
- **Undo is one-way**: it removes the last row on disk (also after a restart), and there is no redo. Undo removes the most recently *added* row, not the one with the latest date.
- **No edit or delete** for arbitrary transactions, and no category budgets or limits.
- **Single user.** Two processes writing the same file at once can overwrite each other's changes (the last save wins).
- Amounts are stored as floats and rounded to 2 decimals in reports. JPY is allowed to have decimals.
