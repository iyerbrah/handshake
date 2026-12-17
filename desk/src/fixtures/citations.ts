// Citations that both documents refer to: each NAV's conflict flag points at
// the other document's NAV.
import { pdfCite, xlsxCite } from './build'

export const PDF_NAV = pdfCite(1, 'Ending capital account balance, 30 September 2026 3,410,000', 492.16, 482.07, 536.64, 492.07)
export const XLSX_NAV = xlsxCite('D12', 'A12', 'Closing balance')

export const PDF_NAV_ID = 'fixture-pdf-nav'
export const XLSX_NAV_ID = 'fixture-xlsx-nav'
