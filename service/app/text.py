"""Small text helpers shared by the extractors."""

import re
from datetime import date, datetime

_TRAILING_DATE = re.compile(r",?\s*\d{1,2}\s+[a-z]+\s+\d{4}$")


def normalise_label(text: str) -> str:
    """'Ending capital account balance, 30 September 2026' -> 'ending capital account balance'."""
    t = " ".join(str(text).replace("’", "'").split()).casefold()
    t = _TRAILING_DATE.sub("", t)
    return t.rstrip(" :.,")


def section_for(text: str, sections: dict[str, str]) -> str | None:
    t = normalise_label(text)
    for heading, section in sections.items():
        if t.startswith(heading):
            return section
    return None


def parse_date(text: str) -> date | None:
    """'30 Sep 2026' or '30 September 2026'. None if it is not a date."""
    t = " ".join(str(text).split())
    for fmt in ("%d %B %Y", "%d %b %Y"):
        try:
            return datetime.strptime(t, fmt).date()
        except ValueError:
            pass
    return None


_DATE_IN_TEXT = re.compile(r"\d{1,2}\s+[A-Za-z]+\s+\d{4}")


def dates_in(text: str) -> list[date]:
    found = [parse_date(m.group()) for m in _DATE_IN_TEXT.finditer(str(text))]
    return [d for d in found if d]


def quarter_start(d: date) -> date:
    return date(d.year, 3 * ((d.month - 1) // 3) + 1, 1)


_CURRENCY = re.compile(r"\b[A-Z]{3}\b")


def find_currency(text: str) -> str | None:
    """'US dollars (USD), whole dollars' -> 'USD'."""
    m = _CURRENCY.search(str(text))
    return m.group() if m else None


def stated_scale(text: str) -> int | None:
    """1000 for 'in thousands', 1,000,000 for 'in millions', None if the text doesn't say."""
    t = str(text).casefold()
    if "thousand" in t:
        return 1000
    if "million" in t:
        return 1_000_000
    return None


def find_scale(text: str) -> int:
    return stated_scale(text) or 1
