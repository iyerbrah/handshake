# GENERATED from contract/openapi.yaml by datamodel-codegen. Do not edit.
# Regenerate with `make gen`; tests/test_contract_sync.py fails if this file is stale.

from __future__ import annotations

from typing import Annotated, Literal
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, RootModel
from enum import IntEnum, StrEnum
from datetime import date


class Health(BaseModel):
    status: Literal['ok']
    contract_version: Annotated[str, Field(description='The `info.version` of this contract that the service implements.')]


class Problem(BaseModel):
    code: Annotated[str, Field(description='Stable machine-readable code. One of `invalid_request`,\n`not_found`, `file_too_large`, `unsupported_media_type`,\n`unreadable_document`, `internal_error`.\n')]
    message: Annotated[str, Field(description='Plain-English explanation for the reviewer.')]


class MediaType(StrEnum):
    application_pdf = 'application/pdf'
    application_vnd_openxmlformats_officedocument_spreadsheetml_sheet = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'


class Value(BaseModel):
    amount: Annotated[str, Field(description='An exact, non-negative decimal amount in canonical form: no sign, no\nthousands separators, no leading zeros, no trailing zeros after the\npoint. One value has exactly one spelling, so equal values compare\nequal as strings.\n', examples=['3410000', '217500.5'], pattern='^(0|[1-9]\\d*)(\\.\\d*[1-9])?$')]
    unit: Annotated[str, Field(description='The unit of `amount`. For money metrics, an ISO 4217 currency code.\nA metric with another unit (for example a percentage) would widen\nthis in the same change that adds the metric.\n', examples=['USD'], pattern='^[A-Z]{3}$')]


class Metric(StrEnum):
    commitment = 'commitment'
    contributions = 'contributions'
    distributions = 'distributions'
    nav = 'nav'
    unfunded_commitment = 'unfunded_commitment'


class Basis(StrEnum):
    period = 'period'
    inception_to_date = 'inception_to_date'
    point_in_time = 'point_in_time'


class EntityLevel(StrEnum):
    partner = 'partner'
    fund = 'fund'


class Method(StrEnum):
    rule = 'rule'
    llm = 'llm'


class ReviewStatus(StrEnum):
    unreviewed = 'unreviewed'
    accepted = 'accepted'
    corrected = 'corrected'


class BBox(BaseModel):
    x0: float
    top: float
    x1: float
    bottom: float


class XlsxCitation(BaseModel):
    kind: Literal['xlsx']
    document_id: Annotated[str, Field(description="The document this citation points into (it may differ from the fact's own document).")]
    sheet: str
    cell: Annotated[str, Field(description='The cell holding the value, for example `D12`.', examples=['D12'])]
    label_cell: Annotated[str, Field(description='The top-left cell of the label, even when the label is merged across cells.', examples=['A12'])]
    label_text: str


class Level(StrEnum):
    high = 'high'
    medium = 'medium'
    low = 'low'


class FlagCode(StrEnum):
    cross_document_conflict = 'cross_document_conflict'
    arithmetic_mismatch = 'arithmetic_mismatch'
    scale_converted = 'scale_converted'
    instruction_like_text = 'instruction_like_text'
    unrecognised_label = 'unrecognised_label'
    metric_not_found = 'metric_not_found'
    llm_proposed = 'llm_proposed'


class Severity(StrEnum):
    error = 'error'
    warning = 'warning'
    info = 'info'


class Scale(IntEnum):
    integer_1 = 1
    integer_1000 = 1000
    integer_1000000 = 1000000


class Action(StrEnum):
    accept = 'accept'
    correct = 'correct'


class Decision(BaseModel):
    id: str
    fact_id: str
    action: Action
    corrected_value: Value | None
    reason: str | None
    reviewer: str
    decided_at: AwareDatetime


class DocumentSummary(BaseModel):
    id: str
    filename: str
    media_type: MediaType
    sha256: Annotated[str, Field(pattern='^[0-9a-f]{64}$')]
    size_bytes: Annotated[int, Field(ge=0)]
    uploaded_at: AwareDatetime
    fund_name: Annotated[str | None, Field(description='As printed in the document, if found.')]
    partner_name: Annotated[str | None, Field(description='As printed in the document, if found.')]
    as_of: Annotated[date | None, Field(description="The date the statement's figures are as of (period end, not issue date), if found.")]
    fact_count: Annotated[int, Field(ge=0)]
    flagged_count: Annotated[int, Field(description='Facts with at least one `error` or `warning` flag.', ge=0)]
    reviewed_count: Annotated[int, Field(ge=0)]


class SheetCell(BaseModel):
    ref: Annotated[str, Field(examples=['D12'])]
    value: Annotated[str | None, Field(description="The cell's value as text, as stored (numbers unformatted).")]


class SheetGrid(BaseModel):
    sheet: str
    rows: list[list[SheetCell]]
    merged_ranges: list[str]


class PdfCitation(BaseModel):
    kind: Literal['pdf']
    document_id: Annotated[str, Field(description="The document this citation points into (it may differ from the fact's own document).")]
    page: Annotated[int, Field(ge=1)]
    line_text: Annotated[str, Field(description='The full line the value was read from, as printed.')]
    bbox: BBox
    page_width: Annotated[float, Field(description='Page width in PDF points.')]
    page_height: Annotated[float, Field(description='Page height in PDF points.')]


class Evidence(BaseModel):
    text: Annotated[str, Field(description='Plain-English statement, for example "Matches page 3 cumulative total (3,250 thousand)".')]
    citations: list[Annotated[PdfCitation | XlsxCitation, Field(discriminator='kind')]]


class Confidence(BaseModel):
    level: Annotated[Level, Field(description='- `high`: a known label matched exactly, and every check that applies passed.\n- `medium`: a known label matched, but a check failed or none could be run.\n- `low`: the label was not matched exactly, or the value came from the LLM fallback.\n')]
    reasons: list[Evidence]


class Flag(BaseModel):
    code: FlagCode
    metric: Annotated[Metric | None, Field(description='The figure a document-level finding is about, for example which\nmetric `metric_not_found` refers to. Null when the flag sits on a\nfact (the fact says its own metric) or concerns no single figure.\n')]
    severity: Annotated[Severity, Field(description='`error` must be resolved by a person; `warning` should be checked; `info` is for awareness.')]
    message: Annotated[str, Field(description='Plain-English explanation for the reviewer.')]
    citations: list[Annotated[PdfCitation | XlsxCitation, Field(discriminator='kind')]]
    related_fact_ids: Annotated[list[str], Field(description='Other facts involved, for example the disagreeing fact in another document.')]


class Fact(BaseModel):
    id: str
    document_id: str
    metric: Metric
    basis: Basis
    entity_level: EntityLevel
    as_of: Annotated[date, Field(description='The date the figure is as of: the end of the period, not the date\nthe statement was issued (30 Sep 2026, not 15 Oct 2026).\n')]
    period_start: Annotated[date | None, Field(description='Set only when `basis` is `period`.')]
    extracted_value: Value
    current_value: Value
    as_printed: Annotated[str, Field(description='The value as it appears in the source. PDF: the printed text, for\nexample "(132,500)" or "217.5". XLSX: the value stored in the cell,\nfor example "-132500".\n')]
    scale: Annotated[Scale, Field(description='Multiplier applied to the printed number. 1 for whole units, 1000 for "in thousands".')]
    citation: Annotated[PdfCitation | XlsxCitation, Field(discriminator='kind')]
    confidence: Confidence
    flags: list[Flag]
    method: Method
    review_status: ReviewStatus
    latest_decision: Decision | None


class AcceptDecisionCreate(BaseModel):
    model_config = ConfigDict(
        extra='forbid',
    )
    action: Literal['accept']
    reviewer: Annotated[str, Field(description='Who made the decision. Free text, since there is no sign-in.', min_length=1)]
    reason: Annotated[str | None, Field(description='Optional note.')] = None


class CorrectDecisionCreate(BaseModel):
    model_config = ConfigDict(
        extra='forbid',
    )
    action: Literal['correct']
    reviewer: Annotated[str, Field(description='Who made the decision. Free text, since there is no sign-in.', min_length=1)]
    corrected_amount: Annotated[str, Field(description='An exact, non-negative decimal amount in canonical form: no sign, no\nthousands separators, no leading zeros, no trailing zeros after the\npoint. One value has exactly one spelling, so equal values compare\nequal as strings.\n', examples=['3410000', '217500.5'], pattern='^(0|[1-9]\\d*)(\\.\\d*[1-9])?$')]
    reason: Annotated[str, Field(description='Why the value was changed. Required.', min_length=1)]


class DocumentDetail(BaseModel):
    document: DocumentSummary
    findings: Annotated[list[Flag], Field(description='Flags about the document as a whole, such as instruction-like text or missing figures.')]
    facts: Annotated[list[Fact], Field(description='In the order the figures appear in the document.')]


class DecisionCreate(RootModel[AcceptDecisionCreate | CorrectDecisionCreate]):
    root: Annotated[AcceptDecisionCreate | CorrectDecisionCreate, Field(discriminator='action')]
