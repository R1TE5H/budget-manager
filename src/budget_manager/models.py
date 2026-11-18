import uuid
from dataclasses import dataclass, field
from enum import StrEnum

from budget_manager.validation import parse_amount, parse_choice, parse_date

class Kind(StrEnum):
    INCOME = "income"
    EXPENSE = "expense"

class Category(StrEnum):
    # Expenses
    FOOD = "food"
    GROCERIES = "groceries"
    SHOPPING = "shopping"
    HOUSING = "housing"
    UTILITIES = "utilities"
    TRANSPORT = "transport"
    HEALTHCARE = "healthcare"
    ENTERTAINMENT = "entertainment"
    SUBSCRIPTIONS = "subscriptions"
    TRAVEL = "travel"
    EDUCATION = "education"

    # Income
    SALARY = "salary"
    FREELANCE = "freelance"
    INVESTMENTS = "investments"
    GIFT = "gift"
    OTHER = "other"

class Currency(StrEnum):
    USD = "USD"
    EUR = "EUR"
    JPY = "JPY"
    CHF = "CHF"
    CAD = "CAD"

INCOME_CATEGORIES = [Category.SALARY, Category.FREELANCE, Category.INVESTMENTS, Category.GIFT, Category.OTHER]
EXPENSE_CATEGORIES = [c for c in Category if c not in INCOME_CATEGORIES] + [Category.OTHER]


def parse_kind(value):
    return parse_choice(value, list(Kind), "kind")


def parse_category(value, kind=None):
    if kind == Kind.INCOME:
        return parse_choice(value, INCOME_CATEGORIES, "income category")
    if kind == Kind.EXPENSE:
        return parse_choice(value, EXPENSE_CATEGORIES, "expense category")
    return parse_choice(value, list(Category), "category")


def parse_currency(value):
    return parse_choice(value, list(Currency), "currency")


@dataclass
class Transaction:
    """Fields are checked when the transaction is created, so an invalid one can't exist."""

    date: str
    kind: Kind
    category: Category
    amount: float
    currency: Currency
    id: str = field(default_factory=lambda: str(uuid.uuid4()))

    def __post_init__(self):
        self.date = parse_date(self.date)
        self.kind = parse_kind(self.kind)
        self.category = parse_category(self.category, self.kind)
        self.amount = parse_amount(self.amount)
        self.currency = parse_currency(self.currency)
