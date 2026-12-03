import math
from datetime import datetime


class ValidationError(ValueError):
    pass

def required(value: str, field: str) -> ValidationError | str:
    if value is None or str(value).strip() == "":
        raise ValidationError(f"{field} is required")
    return str(value).strip()


def parse_date(value: str) -> datetime | ValidationError:
    text = required(value, "date")
    try:
        return datetime.strptime(text, "%Y-%m-%d").date().isoformat()
    except ValueError:
        raise ValidationError(f"date must be a real date in YYYY-MM-DD format (got {text!r})")


def parse_month(value: str) -> datetime | ValidationError:
    text = required(value, "month")
    try:
        return datetime.strptime(text, "%Y-%m").strftime("%Y-%m")
    except ValueError:
        raise ValidationError(f"month must use YYYY-MM format (got {text!r})")


def parse_amount(value: str) -> float | ValidationError:
    text = required(value, "amount")
    try:
        amount = float(text)
    except ValueError:
        raise ValidationError(f"amount must be a number like 18.50 (got {text!r})")
    if not math.isfinite(amount):
        raise ValidationError(f"amount must be a finite number (got {text!r})")
    if amount <= 0:
        raise ValidationError(f"amount must be > 0 (got {text!r})")
    if round(amount, 2) != amount:
        raise ValidationError(f"amount must have at most 2 decimal places (got {text!r})")
    return amount


def parse_choice(value: str, options, field: str) -> ValidationError | str:
    """Match value against a list of enum members, ignoring case."""
    text = required(value, field)
    for option in options:
        if option.value.lower() == text.lower():
            return option
    choices = ", ".join(option.value for option in options)
    raise ValidationError(f"{field} must be one of: {choices} (got {text!r})")
