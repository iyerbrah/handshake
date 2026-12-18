"""Build tiny text-only PDFs for tests: each page is a list of (x, top, text) in points.

Written by hand (no PDF library is a dependency): one Helvetica font, one
content stream per page. pdfplumber reads it like any other PDF.
"""

PAGE_W, PAGE_H = 595, 842


def _escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def make_pdf(pages: list[list[tuple[float, float, str]]]) -> bytes:
    n = len(pages)
    font_id = 3 + 2 * n
    objects = [
        "<< /Type /Catalog /Pages 2 0 R >>",
        "<< /Type /Pages /Kids [%s] /Count %d >>" % (" ".join(f"{3 + 2 * i} 0 R" for i in range(n)), n),
    ]
    for i, lines in enumerate(pages):
        stream = "BT /F1 10 Tf " + " ".join(
            f"1 0 0 1 {x} {PAGE_H - top - 10} Tm ({_escape(t)}) Tj" for x, top, t in lines
        ) + " ET"
        objects.append(
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {PAGE_W} {PAGE_H}] "
            f"/Resources << /Font << /F1 {font_id} 0 R >> >> /Contents {4 + 2 * i} 0 R >>"
        )
        objects.append(f"<< /Length {len(stream)} >>\nstream\n{stream}\nendstream")
    objects.append("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")

    out = b"%PDF-1.4\n"
    offsets = []
    for i, obj in enumerate(objects, 1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n{obj}\nendobj\n".encode("latin-1")
    xref = len(out)
    out += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode()
    out += "".join(f"{o:010d} 00000 n \n" for o in offsets).encode()
    out += f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    return out


def row(top: float, label: str, value: str | None = None) -> list[tuple[float, float, str]]:
    """A label at the left margin and its value in the right-hand column."""
    cells = [(58, top, label)]
    if value is not None:
        cells.append((480, top, value))
    return cells


HEADER = [
    *row(100, "Fund", "Example Fund I, L.P."),
    *row(120, "Partner", "Example Partner LLC"),
    *row(140, "Statement period", "1 July 2026 to 30 September 2026"),
    *row(160, "Statement date", "15 October 2026"),
    *row(180, "Currency", "USD"),
]


def line(top: float, text: str) -> list[tuple[float, float, str]]:
    """One run of words, no value column: e.g. "Fund: Example Fund II, LP"."""
    return [(58, top, text)]


# A statement in a layout the rules do not know (rebuilt from a real-looking sample, invented
# names): "Label: value" header lines, unknown section headings, "$" amounts with cents, no fee line.
OTHER_LAYOUT = [
    *line(50, "Capital Account Statement"),
    *line(110, "Fund: Example Fund II, LP"),
    *line(130, "Limited Partner: Example Holdings LLC"),
    *line(150, "As of: September 30, 2026"),
    *line(170, "Reporting period: July 1, 2026 to September 30, 2026"),
    *line(190, "Currency: USD"),
    *row(240, "Partner's figures since inception", "USD"),
    *row(270, "Total commitment", "$1,000,000.00"),
    *row(290, "Capital contributions to date", "$650,000.00"),
    *row(310, "Unfunded commitment", "$350,000.00"),
    *row(330, "Distributions to date", "$120,000.00"),
    *row(350, "Ending balance (NAV)", "$720,000.00"),
    *row(400, "Capital account activity for the quarter", "USD"),
    *row(430, "Beginning balance (NAV)", "$645,000.00"),
    *row(450, "Capital called and paid", "$50,000.00"),
    *row(470, "Cash distributed", "($15,000.00)"),
    *row(490, "Net investment gain after fees", "$40,000.00"),
    *row(510, "Closing net asset value", "$720,000.00"),
    *line(560, "All distributions are non-recallable. Parentheses indicate a deduction."),
]
