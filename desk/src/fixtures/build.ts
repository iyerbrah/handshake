// Small builders so each fixture fact reads as its ground-truth row. The
// return types are the generated contract types, so tsc checks every fixture
// against the contract.
import type { Confidence, Fact, PdfCitation, XlsxCitation } from '../api/types'

export const PDF_ID = 'fixture-pdf'
export const XLSX_ID = 'fixture-xlsx'
export const SHEET = 'Investor Statement'
export const AS_OF = '2026-09-30'
export const QUARTER_START = '2026-07-01'

// A4 portrait, in PDF points, as pdfplumber reports it for the sample.
const PAGE_WIDTH = 595.2756
const PAGE_HEIGHT = 841.8898

/** A value on a PDF line. Coordinates are the value's own box, read from the sample with pdfplumber. */
export function pdfCite(page: number, lineText: string, x0: number, top: number, x1: number, bottom: number): PdfCitation {
  return {
    kind: 'pdf',
    document_id: PDF_ID,
    page,
    line_text: lineText,
    bbox: { x0, top, x1, bottom },
    page_width: PAGE_WIDTH,
    page_height: PAGE_HEIGHT,
  }
}

/** A value cell in the investor report sheet, with the top-left cell of its (merged) label. */
export function xlsxCite(cell: string, labelCell: string, labelText: string): XlsxCitation {
  return { kind: 'xlsx', document_id: XLSX_ID, sheet: SHEET, cell, label_cell: labelCell, label_text: labelText }
}

type FactInput = Pick<Fact, 'id' | 'document_id' | 'metric' | 'basis' | 'as_printed' | 'citation' | 'confidence'> &
  Partial<Pick<Fact, 'entity_level' | 'period_start' | 'scale' | 'flags'>> & { amount: string }

/** An unreviewed, rule-found fact in USD as of 30 Sep 2026. */
export function makeFact(input: FactInput): Fact {
  return {
    id: input.id,
    document_id: input.document_id,
    metric: input.metric,
    basis: input.basis,
    entity_level: input.entity_level ?? 'partner',
    as_of: AS_OF,
    period_start: input.period_start ?? null,
    extracted_value: { amount: input.amount, unit: 'USD' },
    current_value: { amount: input.amount, unit: 'USD' },
    as_printed: input.as_printed,
    scale: input.scale ?? 1,
    citation: input.citation,
    confidence: input.confidence,
    flags: input.flags ?? [],
    method: 'rule',
    review_status: 'unreviewed',
    latest_decision: null,
  }
}

export function confidence(level: Confidence['level'], ...reasons: Confidence['reasons']): Confidence {
  return { level, reasons }
}
