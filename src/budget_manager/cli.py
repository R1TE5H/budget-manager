"""Command-line interface: parses arguments, calls the service, prints results."""

import argparse
import sys
from datetime import date

from budget_manager.models import Transaction, parse_category, parse_currency, parse_kind
from budget_manager.services import Budget, BudgetError, filter_transactions, summarize
from budget_manager.validation import ValidationError, parse_month

DEFAULT_FILE = "data/sample_transactions.csv"


def build_parser():
    parser = argparse.ArgumentParser(prog="budget-manager", description="Personal budget manager.")
    parser.add_argument("--file", default=DEFAULT_FILE, help=f"CSV file to use (default: {DEFAULT_FILE})")
    commands = parser.add_subparsers(dest="command", required=True)

    add = commands.add_parser("add", help="add an income or expense")
    add.add_argument("--kind", required=True, help="income or expense")
    add.add_argument("--category", required=True, help="e.g. food, housing, salary")
    add.add_argument("--amount", required=True, help="e.g. 18.50")
    add.add_argument("--currency", default="EUR", help="USD, EUR, JPY, CHF or CAD (default: EUR)")
    add.add_argument("--date", default=date.today().isoformat(), help="YYYY-MM-DD (default: today)")

    list_cmd = commands.add_parser("list", help="show transactions")
    list_cmd.add_argument("--month", help="YYYY-MM")
    list_cmd.add_argument("--kind", help="income or expense")
    list_cmd.add_argument("--category")
    list_cmd.add_argument("--currency")

    report = commands.add_parser("report", help="income, expenses and balance per currency")
    report.add_argument("--month", help="YYYY-MM")

    commands.add_parser("undo", help="remove the last added transaction")

    import_cmd = commands.add_parser("import", help="add the valid rows from another CSV file")
    import_cmd.add_argument("source")
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        budget = Budget(args.file)
        for error in budget.errors:
            print(f"Warning: skipped {error}", file=sys.stderr)

        if args.command == "add":
            transaction = Transaction(
                date=args.date, kind=args.kind, category=args.category,
                amount=args.amount, currency=args.currency,
            )
            budget.add(transaction)
            print(f"Added: {format_row(transaction)}")

        elif args.command == "list":
            transactions = filter_transactions(
                budget.transactions,
                month=parse_month(args.month) if args.month else None,
                kind=parse_kind(args.kind) if args.kind else None,
                category=parse_category(args.category) if args.category else None,
                currency=parse_currency(args.currency) if args.currency else None,
            )
            for t in transactions:
                print(format_row(t))
            print(f"{len(transactions)} transaction(s)")

        elif args.command == "report":
            month = parse_month(args.month) if args.month else None
            print_report(summarize(filter_transactions(budget.transactions, month=month)))

        elif args.command == "undo":
            print(f"Removed: {format_row(budget.undo())}")

        elif args.command == "import":
            imported, errors = budget.import_file(args.source)
            for error in errors:
                print(f"Skipped {error}", file=sys.stderr)
            print(f"Imported {len(imported)} transaction(s), skipped {len(errors)}")

    except (ValidationError, BudgetError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    return 0


def format_row(t):
    return f"{t.date}  {t.kind:<7}  {t.category:<13}  {t.amount:>10.2f} {t.currency}  {t.id}"


def print_report(report):
    if not report:
        print("No transactions.")
    for currency, totals in sorted(report.items()):
        print(f"\n[{currency}]")
        print(f"  Income:   {totals['income']:>10.2f}")
        print(f"  Expenses: {totals['expenses']:>10.2f}")
        print(f"  Balance:  {totals['balance']:>10.2f}")
        for category, amount in totals["by_category"].items():
            print(f"    {category:<14} {amount:>10.2f}")
