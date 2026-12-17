// The "Investor Statement" sheet of Investor_Report_Q3_2026.xlsx as a
// SheetGrid: every cell of A1:D21, values as stored (numbers unformatted).
import type { SheetGrid } from '../api/types'
import { SHEET } from './build'

const STORED: Record<string, string> = {
  A1: 'NORTHVALE GROWTH FUND III, L.P. : INVESTOR REPORT',
  A3: 'Limited partner',
  D3: 'Calder Family Office LLC',
  A4: 'Reporting date',
  D4: '30 Sep 2026',
  A5: 'Amounts in',
  D5: 'USD',
  A7: 'CAPITAL POSITION',
  A8: 'Capital committed',
  D8: '5000000',
  A9: 'Paid-in capital',
  D9: '3250000',
  A10: 'Remaining commitment',
  D10: '1750000',
  A11: 'Capital returned to investor',
  D11: '800000',
  A12: 'Closing balance',
  D12: '3401000',
  A14: 'MOVEMENT IN CLOSING BALANCE, QUARTER TO 30 SEP 2026',
  A15: 'Opening balance',
  D15: '3150000',
  A16: 'Paid-in during quarter',
  D16: '250000',
  A17: 'Investment gain',
  D17: '180000',
  A18: 'Management fee',
  D18: '-37500',
  A19: 'Returned during quarter',
  D19: '-132500',
  A21: 'Prepared by the investor relations team. Figures subject to final audit.',
}

const COLUMNS = ['A', 'B', 'C', 'D']
const ROW_COUNT = 21

export const INVESTOR_SHEET: SheetGrid = {
  sheet: SHEET,
  rows: Array.from({ length: ROW_COUNT }, (_, i) =>
    COLUMNS.map((column) => {
      const ref = `${column}${i + 1}`
      return { ref, value: STORED[ref] ?? null }
    }),
  ),
  merged_ranges: [
    'A1:D1',
    'A3:C3',
    'A4:C4',
    'A5:C5',
    'A7:D7',
    'A8:C8',
    'A9:C9',
    'A10:C10',
    'A11:C11',
    'A12:C12',
    'A14:D14',
    'A15:C15',
    'A16:C16',
    'A17:C17',
    'A18:C18',
    'A19:C19',
    'A21:D21',
  ],
}
