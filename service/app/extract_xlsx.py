"""Read a capital account statement laid out as a spreadsheet.

Layout handled: one label per row (often merged across A:C), its value in the
first non-empty cell to the right of the label (D). Rows whose label spans the
whole width are headings; a heading the registry knows starts a section, any
other label-only row ends it. Values are read only inside figure sections.
"""

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from io import BytesIO

import openpyxl
from openpyxl.cell.cell import Cell
from openpyxl.worksheet.worksheet import Worksheet

from app import findings, registry
from app.money import is_printed_number, parse_printed, signed_text
from app.records import Extraction, NewFact
from app.text import dates_in, find_currency, find_scale, normalise_label, parse_date, quarter_start, section_for


@dataclass
class _Row:
    label_cell: Cell  # top-left cell of the label, even when merged
    label: str
    label_end_col: int  # last column the label covers
    value_cell: Cell | None  # first non-empty cell to the right of the label


def _cell_number(value) -> tuple[Decimal, str] | None:
    """(signed amount, as stored) for a numeric cell, or a text cell holding a printed number."""
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return Decimal(value), str(value)
    if isinstance(value, float):
        return Decimal(repr(value)), repr(value)  # repr is the shortest exact round-trip of the stored double
    if isinstance(value, str) and is_printed_number(value):
        return parse_printed(value), value
    return None


def _as_date(value) -> date | None:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    return parse_date(str(value)) if value is not None else None


def _rows(ws: Worksheet):
    merged_end = {}  # top-left coordinate -> last column of its merged range
    for rng in ws.merged_cells.ranges:
        merged_end[(rng.min_row, rng.min_col)] = rng.max_col
    for row in ws.iter_rows():
        cells = [c for c in row if c.value is not None and str(c.value).strip() != ""]
        if not cells:
            continue
        first = cells[0]
        end_col = merged_end.get((first.row, first.column), first.column)
        value_cell = next((c for c in cells[1:] if c.column > end_col), None)
        yield _Row(first, str(first.value).strip(), end_col, value_cell)


def extract_xlsx(document_id: str, content: bytes) -> Extraction:
    wb = openpyxl.load_workbook(BytesIO(content), data_only=True)  # cached values, not formulas
    out = Extraction()
    meta: dict = {}
    movement_heading = ""
    raw_facts: list[tuple] = []  # facts and supports wait for meta (as_of, currency, scale),
    raw_supports: list[tuple] = []  # which may come later in the sheet
    injection_cites, injection_quotes = [], []

    for ws in wb.worksheets:
        section: str | None = None
        for row in _rows(ws):
            def cite(cell: Cell) -> dict:
                return {
                    "kind": "xlsx", "document_id": document_id, "sheet": ws.title,
                    "cell": cell.coordinate, "label_cell": row.label_cell.coordinate, "label_text": row.label,
                }

            # Any text cell may carry an instruction aimed at software. Flag it; never act on it.
            for c in (row.label_cell, row.value_cell):
                if c is not None and isinstance(c.value, str) and registry.looks_like_instruction(c.value):
                    injection_cites.append(cite(c))
                    injection_quotes.append(c.value.strip())

            label = normalise_label(row.label)
            heading = section_for(row.label, registry.SECTIONS)
            if heading:
                section = heading
                out.sections_found += 1
                if heading == "movement":
                    movement_heading = row.label
                continue

            if section is None:
                key = registry.META.get(label)
                if key and row.value_cell is not None:
                    meta.setdefault(key, row.value_cell.value)
                elif out.fund_name is None and row.value_cell is None and " : " in row.label:
                    # Title row, e.g. "NORTHVALE GROWTH FUND III, L.P. : INVESTOR REPORT"
                    meta.setdefault("fund", row.label.split(" : ")[0].strip())
                continue

            if row.value_cell is None:
                section = None  # a label-only row that is not a known heading ends the section
                continue

            number = _cell_number(row.value_cell.value)
            if number is None:
                continue
            signed, as_printed = number
            fig = registry.lookup(section, label)
            if fig is None:
                out.findings.append(findings.unrecognised_label(row.label, as_printed, cite(row.value_cell)))
            elif fig.support:
                raw_supports.append((fig.support, signed, as_printed, cite(row.value_cell)))
            else:
                raw_facts.append((fig, section, signed, as_printed, cite(row.value_cell)))

    if injection_cites:
        out.findings.insert(0, findings.instruction_like_text(injection_cites, injection_quotes))

    out.fund_name = meta.get("fund")
    out.partner_name = meta.get("partner")
    out.as_of = _as_date(meta.get("as_of"))
    currency_text = str(meta.get("currency", ""))
    unit = find_currency(currency_text) or "XXX"  # ISO 4217 "no currency": never guess one
    scale = find_scale(currency_text)
    period_start = None
    if "quarter" in movement_heading.casefold():
        end = (dates_in(movement_heading) or [out.as_of])[0]
        period_start = quarter_start(end) if end else None

    for key, signed, as_printed, citation in raw_supports:
        # Supporting figures keep their printed sign: the roll-forward adds them as they are.
        out.supports.setdefault(key, {
            "amount": signed_text(signed * scale), "as_printed": as_printed, "scale": scale, "citation": citation,
        })

    if out.as_of is None:
        # No date, no facts: a figure without its date cannot be compared or trusted.
        # But it was found, so say so, and where, rather than reporting it as missing.
        for fig, section, _signed, _printed, citation, *_ in raw_facts:
            name = registry.figure_name(fig.metric, fig.basis, registry.SECTION_ENTITY[section])
            out.findings.append(findings.undated_figure(fig.metric, name, f"in {citation['cell']}", citation))
        return out

    for fig, section, signed, as_printed, citation in raw_facts:
        out.facts.append(NewFact(
            metric=fig.metric, basis=fig.basis, entity_level=registry.SECTION_ENTITY[section],
            as_of=out.as_of, period_start=period_start if fig.basis == "period" else None,
            amount=abs(signed) * scale, unit=unit, as_printed=as_printed, scale=scale, citation=citation,
        ))
    return out
