import type { DocumentDetail, SheetGrid } from '../api/types'
import { XLSX_ID } from './build'
import { PDF_DOCUMENT } from './pdfDocument'
import { INVESTOR_SHEET } from './sheet'
import { XLSX_DOCUMENT } from './xlsxDocument'

/** Newest first, as GET /documents returns them. */
export const FIXTURE_DOCUMENTS: readonly DocumentDetail[] = [XLSX_DOCUMENT, PDF_DOCUMENT]

/** Sheets by document id, then sheet name. */
export const FIXTURE_SHEETS: Readonly<Record<string, Readonly<Record<string, SheetGrid>>>> = {
  [XLSX_ID]: { [INVESTOR_SHEET.sheet]: INVESTOR_SHEET },
}
