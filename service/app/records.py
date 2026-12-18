"""Plain records passed between the extractors, the store and the read side.

Citations and findings are kept as dicts already in the contract's shape
(PdfCitation / XlsxCitation / Flag), so they can be stored as JSON and returned as-is.
"""

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal


@dataclass(frozen=True)
class NewFact:
    """A figure as an extractor found it. `amount` is a positive magnitude."""

    metric: str
    basis: str
    entity_level: str
    as_of: date
    period_start: date | None
    amount: Decimal
    unit: str
    as_printed: str
    scale: int
    citation: dict
    method: str = "rule"


@dataclass
class Extraction:
    """What an extractor returns for one file."""

    fund_name: str | None = None
    partner_name: str | None = None
    as_of: date | None = None
    facts: list[NewFact] = field(default_factory=list)
    findings: list[dict] = field(default_factory=list)
    supports: dict = field(default_factory=dict)
    # How many known section headings were found. 0 means the layout was not recognised.
    sections_found: int = 0


@dataclass
class NewDocument:
    id: str
    sha256: str
    filename: str
    media_type: str
    content: bytes
    fund_name: str | None = None
    partner_name: str | None = None
    as_of: date | None = None
    facts: list[NewFact] = field(default_factory=list)
    # Findings that depend only on the text (instruction-like text, unrecognised labels).
    # The text never changes, so these are worked out once, at upload.
    findings: list[dict] = field(default_factory=list)
    # Figures the checks need that are not facts themselves: opening balance, gain,
    # fee, the page 3 history. Key -> {"amount": signed decimal string, "as_printed", "citation"}.
    supports: dict = field(default_factory=dict)


@dataclass(frozen=True)
class StoredDecision:
    id: str
    fact_id: str
    action: str
    corrected_amount: Decimal | None
    unit: str | None
    reason: str | None
    reviewer: str
    decided_at: str


@dataclass(frozen=True)
class StoredFact:
    id: str
    document_id: str
    seq: int
    metric: str
    basis: str
    entity_level: str
    as_of: date
    period_start: date | None
    extracted_amount: Decimal
    unit: str
    as_printed: str
    scale: int
    citation: dict
    method: str
    latest_decision: StoredDecision | None

    @property
    def current_amount(self) -> Decimal:
        """The latest decision wins: a correction replaces the value, an accept confirms the extracted one."""
        d = self.latest_decision
        if d is not None and d.action == "correct":
            return d.corrected_amount
        return self.extracted_amount

    @property
    def review_status(self) -> str:
        d = self.latest_decision
        if d is None:
            return "unreviewed"
        return "corrected" if d.action == "correct" else "accepted"


@dataclass(frozen=True)
class StoredDocument:
    id: str
    sha256: str
    filename: str
    media_type: str
    size_bytes: int
    uploaded_at: str
    fund_name: str | None
    partner_name: str | None
    as_of: date | None
    findings: list[dict]
    supports: dict
