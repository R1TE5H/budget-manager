# Exit Ticket

## What did you verify?
`test_undo_after_restart_removes_last_row` in `tests/test_services.py`. It adds two transactions, then creates a
new `Budget` from the same file (like restarting the app) and calls `undo()`. It asserts that `undo()` returns the
second transaction and that only the first one is left in the file. This shows undo works from the file itself, not
from memory.

## Which boundary changed your design?
A database file with an invalid row in it (e.g. after a hand edit). My original approach loaded only the valid rows
and saved them back on every change, which would have silently deleted the bad rows. I changed `Budget.save()` to
refuse to save while the file has invalid rows. `list` and `report` still work, but the user has to fix the CSV first.

## What would you refactor next?
`parse_amount` in `validation.py`. Amounts are stored as `float`, so the 2-decimal check relies on
`round(amount, 2) != amount` and totals can pick up float rounding errors. In Release 2 I would switch amounts to
`Decimal` so money values are exact.
