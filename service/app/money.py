"""Exact amounts. Decimal in Python, one canonical string in JSON. Never float."""

import re
from decimal import Decimal

# "5,000,000", "217.5", "1,000,000.00". Thousands separators must be in the right places.
_NUMBER = re.compile(r"\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?")

# One optional leading symbol. It never sets the unit: "$" could be USD, CAD or AUD.
_SYMBOLS = "$€£"


def _drop_symbol(t: str) -> tuple[str, bool]:
    if t and t[0] in _SYMBOLS:
        return t[1:], True
    return t, False


def parse_printed(text: str) -> Decimal:
    """A number as printed in a document, with its sign. Parentheses mean negative.
    "$1,000,000.00", "($15,000.00)" and "$(15,000.00)" are read; one symbol at most.

    Raises ValueError if the text is not a plain number.
    """
    t, outer = _drop_symbol(text.strip())
    negative = False
    if t.startswith("(") and t.endswith(")"):
        negative, t = True, t[1:-1].strip()
    elif t.startswith("-"):
        negative, t = True, t[1:]
    t, inner = _drop_symbol(t)
    if (outer and inner) or not _NUMBER.fullmatch(t):
        raise ValueError(f"not a number: {text!r}")
    value = Decimal(t.replace(",", ""))
    return -value if negative else value


def is_printed_number(text: str) -> bool:
    try:
        parse_printed(text)
        return True
    except ValueError:
        return False


def canonical(amount: Decimal) -> str:
    """The contract's DecimalString: no sign, no separators, no leading or trailing zeros.

    Facts carry magnitudes, so a negative amount here is a bug in the caller.
    """
    if not isinstance(amount, Decimal):  # a float would already have lost exactness
        raise TypeError(f"expected Decimal, got {type(amount).__name__}")
    if not amount.is_finite() or amount < 0:
        raise ValueError(f"amount must be a finite, non-negative Decimal: {amount}")
    text = format(abs(amount), "f")  # abs() turns -0 into 0
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text


def signed_text(amount: Decimal) -> str:
    """A signed amount in the same single spelling, for supporting figures: "-37500", "217500"."""
    return ("-" if amount < 0 else "") + canonical(abs(amount))


def display(amount: Decimal) -> str:
    """For messages: 3410000 -> "3,410,000"; -37500 -> "(37,500)"."""
    text = f"{Decimal(canonical(abs(amount))):,f}"
    return f"({text})" if amount < 0 else text
