## Overall Project structure
Created two primary directories: `src/budget_manager` and `tests`. Secondary directory called `data` 
containing seed data
- The `src` directory contains all the source code for the cli.
- The `tests` directory contains test code using `pytest` to validate source code functionality
- The `data` directory contains `sample_transactions.csv` (the default database) and `import_example.csv` 
(rows for testing imports)

## `src`
Each file only depends on the files listed above it.
- `validation` is a file for creating methods that will validate the values of different items
- `models` defines the `Kind`, `Category` and `Currency` enums and the `Transaction` class. A `Transaction` 
validates its fields when it is created, so an invalid one can't exist
- `storage` reads and writes transactions to the CSV file. Loading returns the valid rows plus an error message for 
each bad row
- `services` contains the `Budget` class (add, undo, import) and the `list`/`report` logic. Every change is saved to 
the file immediately
- `cli` parses the command line arguments with `argparse`, calls `services`, and prints the results

## `tests`
Tests are split into `test_validation`, `test_storage`, `test_services` and `test_cli` (the `models` checks are in 
`test_validation`). The tests cover normal cases, boundary values, bad CSV rows, save/load round trips, and a full 
add → list → report → undo run through the CLI.

## Design decisions
- **CSV as the database**: simple and easy to read or edit by hand. Saves write to a temp file first and then replace 
the original, so a crash never leaves a half-written file
- **Validate at creation**: all checks happen in one place, so `add`, `import` and loading the file all follow the 
same rules
- **Undo removes the last row in the file**: no separate history is stored, so undo still works after a restart
- **Invalid rows block saving**: saving would rewrite the file without the bad rows and silently delete them, so the 
user has to fix the file first
- **No currency conversion**: reports show totals per currency instead of mixing them
