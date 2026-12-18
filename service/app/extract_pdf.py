"""Read a capital account statement PDF by word position.

pdfplumber finds no tables in these statements, so lines are rebuilt from word
positions. Each line is split at the first wide gap between words: the left part
is the label, the right part the value (values sit in a right-hand column).

Sections work as in the spreadsheet reader: a heading the registry knows opens a
section; once a section has had a figure, a line with no value closes it (a page
footer, a note). Values are read only inside figure sections, at known labels.

The history table (page 3) is read column by column: each number belongs to the
column heading whose right edge it lines up with, so empty cells stay empty.
"""

import re
from dataclasses import dataclass
from datetime import date, timedelta
from io import BytesIO

import pdfplumber

from app import findings, registry
from app.money import is_printed_number, parse_printed, signed_text
from app.records import Extraction, NewFact
from app.text import dates_in, find_currency, find_scale, normalise_label, parse_date, section_for, stated_scale

GAP = 40  # points; wider than any space inside a label, narrower than label-to-value
SAME_LINE = 2  # points; words whose tops differ by less are on the same line
_QUARTER = re.compile(r"^q([1-4]) (\d{4})$")


@dataclass
class _Line:
    words: list[dict]
    split: int  # index of the first value word; len(words) if the line has no value

    @property
    def text(self) -> str:
        return " ".join(w["text"] for w in self.words)

    @property
    def label(self) -> str:
        return " ".join(w["text"] for w in self.words[: self.split])

    @property
    def value_words(self) -> list[dict]:
        return self.words[self.split:]

    @property
    def value_text(self) -> str:
        return " ".join(w["text"] for w in self.value_words)


def _lines(page) -> list[_Line]:
    lines: list[list[dict]] = []
    for w in sorted(page.extract_words(), key=lambda w: (w["top"], w["x0"])):
        if lines and abs(w["top"] - lines[-1][0]["top"]) < SAME_LINE:
            lines[-1].append(w)
        else:
            lines.append([w])
    out = []
    for words in lines:
        words.sort(key=lambda w: w["x0"])
        split = next((i for i in range(1, len(words)) if words[i]["x0"] - words[i - 1]["x1"] > GAP), len(words))
        out.append(_Line(words, split))
    return out


def _bbox(words: list[dict]) -> dict:
    return {  # PDF points, origin top-left; 2 decimals is far finer than anyone can see
        "x0": round(float(min(w["x0"] for w in words)), 2), "top": round(float(min(w["top"] for w in words)), 2),
        "x1": round(float(max(w["x1"] for w in words)), 2), "bottom": round(float(max(w["bottom"] for w in words)), 2),
    }


def _quarter_end(q: int, year: int) -> date:
    return date(year + (q == 4), (3 * q) % 12 + 1, 1) - timedelta(days=1)


def extract_pdf(document_id: str, content: bytes) -> Extraction:
    out = Extraction()
    meta: dict[str, str] = {}
    # Figures wait for the header (date, currency), then get their scale.
    raw_facts: list[tuple] = []  # (figure, section, signed, as_printed, citation, section scale or None)
    raw_supports: list[tuple] = []  # (key, signed, as_printed, citation, section scale or None)
    raw_history: list[tuple] = []  # (row label, column, signed, as_printed, citation, section scale or None)
    injection_cites, injection_quotes = [], []

    with pdfplumber.open(BytesIO(content)) as pdf:
        for page_no, page in enumerate(pdf.pages, 1):
            section, section_text, seen_figure, columns = None, "", False, {}

            for line in _lines(page):
                def cite(words: list[dict]) -> dict:
                    return {
                        "kind": "pdf", "document_id": document_id, "page": page_no, "line_text": line.text,
                        "bbox": _bbox(words), "page_width": float(page.width), "page_height": float(page.height),
                    }

                # Any line may carry an instruction aimed at software. Flag it; never act on it.
                if registry.looks_like_instruction(line.text):
                    injection_cites.append(cite(line.words))
                    injection_quotes.append(line.text)

                heading = section_for(line.text, registry.SECTIONS)
                if heading and not line.value_words:
                    section, section_text, seen_figure, columns = heading, line.text, False, {}
                    out.sections_found += 1
                    continue

                if section is None:
                    key = registry.META.get(normalise_label(line.label))
                    if key and line.value_words:
                        meta.setdefault(key, line.value_text)
                    continue

                if not line.value_words:
                    if seen_figure:
                        section = None  # footer or note after the figures: the section is over
                    else:
                        section_text += " " + line.text  # subtitle, e.g. "(USD in thousands)"
                    continue

                scale = stated_scale(section_text)

                if section == "history":
                    if not columns:
                        named = {normalise_label(w["text"]): w for w in line.value_words}
                        columns = {registry.HISTORY_COLUMNS[n]: w for n, w in named.items() if n in registry.HISTORY_COLUMNS}
                        continue
                    seen_figure = True
                    for w in line.value_words:
                        if not is_printed_number(w["text"]):
                            continue
                        column = min(columns, key=lambda c: abs(columns[c]["x1"] - w["x1"]))  # right-aligned
                        raw_history.append((normalise_label(line.label), column, parse_printed(w["text"]),
                                            w["text"], cite([w]), scale))
                    continue

                if not is_printed_number(line.value_text):
                    continue
                seen_figure = True
                signed, as_printed = parse_printed(line.value_text), line.value_text
                citation = cite(line.value_words)
                fig = registry.lookup(section, normalise_label(line.label))
                if fig is None:
                    out.findings.append(findings.unrecognised_label(line.label, as_printed, citation))
                elif fig.support:
                    raw_supports.append((fig.support, signed, as_printed, citation, scale))
                else:
                    raw_facts.append((fig, section, signed, as_printed, citation, scale))

    if injection_cites:
        out.findings.insert(0, findings.instruction_like_text(injection_cites, injection_quotes))

    out.fund_name = meta.get("fund")
    out.partner_name = meta.get("partner")
    period = dates_in(meta.get("period", ""))
    period_start = period[0] if len(period) == 2 else None
    out.as_of = period[-1] if period else parse_date(meta.get("as_of", ""))  # never the issue date
    currency_text = meta.get("currency", "")
    unit = find_currency(currency_text) or "XXX"  # ISO 4217 "no currency": never guess one
    doc_scale = find_scale(currency_text)

    for key, signed, as_printed, citation, scale in raw_supports:
        s = scale or doc_scale
        out.supports.setdefault(key, {"amount": signed_text(signed * s), "as_printed": as_printed, "scale": s, "citation": citation})

    if raw_history:
        history = {"quarters": [], "cumulative": {}}
        by_quarter: dict[str, dict] = {}
        for row, column, signed, as_printed, citation, scale in raw_history:
            s = scale or doc_scale
            entry = {"amount": signed_text(signed * s), "as_printed": as_printed, "scale": s, "citation": citation}
            if row == registry.HISTORY_TOTAL_ROW:
                history["cumulative"][column] = entry
            elif m := _QUARTER.match(row):
                if row not in by_quarter:
                    by_quarter[row] = {
                        "quarter": f"Q{m.group(1)} {m.group(2)}",
                        "quarter_end": _quarter_end(int(m.group(1)), int(m.group(2))).isoformat(),
                    }
                    history["quarters"].append(by_quarter[row])
                by_quarter[row][column] = entry  # an empty cell simply has no entry
            else:
                out.findings.append(findings.unrecognised_label(row, as_printed, citation))
        out.supports["history"] = history

    if out.as_of is None:
        # No date, no facts: a figure without its date cannot be compared or trusted.
        # But it was found, so say so, and where, rather than reporting it as missing.
        for fig, section, _signed, _printed, citation, *_ in raw_facts:
            name = registry.figure_name(fig.metric, fig.basis, registry.SECTION_ENTITY[section])
            out.findings.append(findings.undated_figure(fig.metric, name, f"on page {citation['page']}", citation))
        return out

    for fig, section, signed, as_printed, citation, scale in raw_facts:
        s = scale or doc_scale
        out.facts.append(NewFact(
            metric=fig.metric, basis=fig.basis, entity_level=registry.SECTION_ENTITY[section],
            as_of=out.as_of, period_start=period_start if fig.basis == "period" else None,
            amount=abs(signed) * s, unit=unit, as_printed=as_printed, scale=s, citation=citation,
        ))
    return out
