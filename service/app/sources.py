"""The source, for the desk to show beside a figure: a rendered PDF page, or a sheet as a grid."""

from datetime import date, datetime
from io import BytesIO

import openpyxl
import pdfplumber

from app.contract import SheetCell, SheetGrid

RESOLUTION = 144  # dpi: 2 pixels per PDF point, sharp enough to read and highlight a figure


def page_png(content: bytes, page: int) -> bytes | None:
    """The whole page as PNG, or None if there is no such page."""
    with pdfplumber.open(BytesIO(content)) as pdf:
        if not 1 <= page <= len(pdf.pages):
            return None
        image = pdf.pages[page - 1].to_image(resolution=RESOLUTION).original
    buf = BytesIO()
    image.save(buf, format="PNG")
    return buf.getvalue()


def _as_text(value) -> str | None:
    """The cell as stored, numbers unformatted: 3401000 -> "3401000", -132500 -> "-132500"."""
    if value is None:
        return None
    if isinstance(value, float):
        return repr(value)
    if isinstance(value, datetime):
        return value.date().isoformat() if value.time() == datetime.min.time() else value.isoformat()
    if isinstance(value, date):
        return value.isoformat()
    return str(value)


def sheet_grid(content: bytes, sheet: str) -> SheetGrid | None:
    """Every cell from A1 to the sheet's last used cell, or None if there is no such sheet."""
    wb = openpyxl.load_workbook(BytesIO(content), data_only=True)
    if sheet not in wb.sheetnames:
        return None
    ws = wb[sheet]
    rows = [
        [SheetCell(ref=c.coordinate, value=_as_text(c.value)) for c in row]
        for row in ws.iter_rows(min_row=1, min_col=1, max_row=ws.max_row, max_col=ws.max_column)
    ]
    merged = sorted(ws.merged_cells.ranges, key=lambda r: (r.min_row, r.min_col))
    return SheetGrid(sheet=ws.title, rows=rows, merged_ranges=[r.coord for r in merged])
