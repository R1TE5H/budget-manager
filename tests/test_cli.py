import shutil
from pathlib import Path

import pytest

from budget_manager.cli import main

DATA = Path(__file__).parent.parent / "data"


@pytest.fixture
def db(tmp_path):
    """A copy of the sample database, so tests never change the real file."""
    path = tmp_path / "db.csv"
    shutil.copy(DATA / "sample_transactions.csv", path)
    return str(path)


def test_add_list_report_undo(db, capsys):
    assert main(["--file", db, "add", "--kind", "expense", "--category", "food", "--amount", "18.50", "--date", "2026-10-01"]) == 0
    assert main(["--file", db, "list", "--month", "2026-10"]) == 0
    assert "1 transaction(s)" in capsys.readouterr().out

    main(["--file", db, "report", "--month", "2026-10"])
    assert "Balance:      -18.50" in capsys.readouterr().out

    assert main(["--file", db, "undo"]) == 0
    main(["--file", db, "list"])
    assert "20 transaction(s)" in capsys.readouterr().out


def test_list_with_no_filters_shows_everything(db, capsys):
    main(["--file", db, "list"])
    assert "20 transaction(s)" in capsys.readouterr().out


def test_add_negative_amount_is_rejected(db, capsys):
    assert main(["--file", db, "add", "--kind", "expense", "--category", "food", "--amount", "-5"]) == 1
    assert capsys.readouterr().err == "Error: amount must be > 0 (got '-5')\n"


def test_add_requires_kind_category_and_amount(db, capsys):
    with pytest.raises(SystemExit) as exc:
        main(["--file", db, "add", "--kind", "expense", "--category", "food"])
    assert exc.value.code == 2
    assert "the following arguments are required: --amount" in capsys.readouterr().err


def test_bad_filter_is_rejected(db, capsys):
    assert main(["--file", db, "list", "--currency", "GBP"]) == 1
    assert "currency must be one of: USD, EUR, JPY, CHF, CAD (got 'GBP')" in capsys.readouterr().err


def test_import_keeps_valid_rows_and_reports_bad_ones(db, capsys):
    assert main(["--file", db, "import", str(DATA / "import_example.csv")]) == 0
    captured = capsys.readouterr()
    assert "Imported 1 transaction(s), skipped 12" in captured.out
    assert "Skipped Row 3: amount must be > 0 (got '-12.00')" in captured.err
