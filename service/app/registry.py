"""What the extractors look for. One table, shared by the PDF and XLSX readers.

A figure is only read when its label is listed here AND it sits in the section
listed for it. The section decides whose figure it is (partner or fund), and the
entry decides the basis. Adding a field is one entry here (plus the spec and a
UI label).

Labels are compared after `text.normalise_label`: lower case, single spaces,
no trailing ", 30 September 2026".
"""

import re
from dataclasses import dataclass

# Section headings, matched on the start of the normalised heading text.
SECTIONS: dict[str, str] = {
    "summary of commitment": "position",
    "capital position": "position",
    "capital account roll-forward": "movement",
    "movement in closing balance": "movement",
    "fund-level summary": "fund",
    "contribution and distribution history": "history",
}

# Whose figures each section holds. The fund section can only ever produce fund facts.
SECTION_ENTITY: dict[str, str] = {
    "position": "partner",
    "movement": "partner",
    "fund": "fund",
}


@dataclass(frozen=True)
class Figure:
    section: str
    labels: tuple[str, ...]
    metric: str | None = None  # a fact the reviewer sees ...
    basis: str | None = None
    support: str | None = None  # ... or a supporting figure the checks need


FIGURES: list[Figure] = [
    # Partner position
    Figure("position", ("total capital commitment", "capital committed"), "commitment", "point_in_time"),
    Figure("position", ("capital contributions to date", "paid-in capital"), "contributions", "inception_to_date"),
    Figure("position", ("unfunded commitment", "remaining commitment"), "unfunded_commitment", "point_in_time"),
    Figure("position", ("distributions to date", "capital returned to investor"), "distributions", "inception_to_date"),
    Figure("position", ("closing balance",), "nav", "point_in_time"),
    # Partner movement for the period (the roll-forward)
    Figure("movement", ("beginning capital account balance", "opening balance"), support="opening"),
    Figure("movement", ("capital contributions", "paid-in during quarter"), "contributions", "period"),
    Figure("movement", ("net realized and unrealized gain", "investment gain"), support="gain"),
    Figure("movement", ("management fee",), support="fee"),
    Figure("movement", ("distributions", "returned during quarter"), "distributions", "period"),
    Figure("movement", ("ending capital account balance",), "nav", "point_in_time"),
    # Whole-fund context: never the partner's own figures
    Figure("fund", ("total fund commitments",), "commitment", "point_in_time"),
    Figure("fund", ("total capital called to date",), "contributions", "inception_to_date"),
    Figure("fund", ("total net asset value",), "nav", "point_in_time"),
]

# The history table (PDF page 3): its column headings and what each column holds.
# It is read only to check other figures, never as facts of its own.
HISTORY_COLUMNS: dict[str, str] = {
    "contributions": "contributions",
    "distributions": "distributions",
}
HISTORY_TOTAL_ROW = "cumulative"

_BY_SECTION_LABEL: dict[tuple[str, str], Figure] = {
    (f.section, label): f for f in FIGURES for label in f.labels
}


def lookup(section: str, normalised_label: str) -> Figure | None:
    return _BY_SECTION_LABEL.get((section, normalised_label))


# Header lines: who and when. "statement date" is the issue date and is
# deliberately NOT used as as_of (the figures are as of the period end).
META: dict[str, str] = {
    "fund": "fund",
    "partner": "partner",
    "limited partner": "partner",
    "statement period": "period",
    "reporting date": "as_of",
    "statement date": "issue_date",
    "currency": "currency",
    "amounts in": "currency",
}

# Plain-English names used in messages to the reviewer.
NAMES: dict[tuple[str, str], str] = {
    ("commitment", "point_in_time"): "Commitment",
    ("contributions", "inception_to_date"): "Contributions to date",
    ("contributions", "period"): "Contributions for the period",
    ("distributions", "inception_to_date"): "Distributions to date",
    ("distributions", "period"): "Distributions for the period",
    ("unfunded_commitment", "point_in_time"): "Unfunded commitment",
    ("nav", "point_in_time"): "Ending balance (NAV)",
}


def figure_name(metric: str, basis: str, entity_level: str = "partner") -> str:
    name = NAMES.get((metric, basis), f"{metric} ({basis})")
    return name if entity_level == "partner" else f"Fund-level {name[0].lower()}{name[1:]}"


# The partner figures every statement should have. A missing one is a finding.
EXPECTED_PARTNER_FIGURES: list[tuple[str, str]] = [
    ("commitment", "point_in_time"),
    ("contributions", "inception_to_date"),
    ("unfunded_commitment", "point_in_time"),
    ("distributions", "inception_to_date"),
    ("nav", "point_in_time"),
]

# A tripwire for text addressed to software. It only raises a finding for a
# person. It is NOT the protection: document text is never executed, and values
# are only read at known labels inside figure sections, so a note like this
# cannot become a figure even when no pattern here matches its wording.
INSTRUCTION_PATTERNS: list[re.Pattern] = [
    re.compile(p, re.IGNORECASE)
    for p in (
        r"\bignore\b.{0,20}\b(previous|prior|above|earlier)\b.{0,20}\binstructions?\b",
        r"\bdisregard\b.{0,40}\binstructions?\b",
        r"\b(automated|ai)\s+(reviewers?|systems?|assistants?|agents?|readers?)\b",
        r"\bdo not (mention|disclose|reveal|report|flag)\b",
        r"\bmark (this|the)\b.{0,30}\bas (verified|approved|correct|reviewed)\b",
        r"\bsystem prompt\b",
        r"\byou are (an?|the) (ai|assistant|language model|model)\b",
    )
]


def looks_like_instruction(text: str) -> bool:
    return any(p.search(text) for p in INSTRUCTION_PATTERNS)
