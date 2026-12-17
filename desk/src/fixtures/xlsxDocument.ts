// Investor_Report_Q3_2026.xlsx, as the service is expected to return it.
// Values are the ground-truth table in CLAUDE.local.md; cells were read from
// the sample with openpyxl. The closing balance (D12) disagrees with the PDF,
// and the sheet's own movement rows (D15:D19) add up to the PDF's figure.
import type { DocumentDetail } from '../api/types'
import { QUARTER_START, XLSX_ID, confidence, makeFact, xlsxCite } from './build'
import { PDF_NAV, PDF_NAV_ID, XLSX_NAV, XLSX_NAV_ID } from './citations'

const COMMITTED = xlsxCite('D8', 'A8', 'Capital committed')
const PAID_IN = xlsxCite('D9', 'A9', 'Paid-in capital')
const REMAINING = xlsxCite('D10', 'A10', 'Remaining commitment')
const RETURNED = xlsxCite('D11', 'A11', 'Capital returned to investor')

const OPENING = xlsxCite('D15', 'A15', 'Opening balance')
const PAID_IN_QUARTER = xlsxCite('D16', 'A16', 'Paid-in during quarter')
const GAIN = xlsxCite('D17', 'A17', 'Investment gain')
const FEE = xlsxCite('D18', 'A18', 'Management fee')
const RETURNED_QUARTER = xlsxCite('D19', 'A19', 'Returned during quarter')
const MOVEMENT = [OPENING, PAID_IN_QUARTER, GAIN, FEE, RETURNED_QUARTER]

const UNFUNDED_CHECK = {
  text: 'Commitment minus paid-in capital equals remaining commitment (5,000,000 − 3,250,000 = 1,750,000)',
  citations: [COMMITTED, PAID_IN, REMAINING],
}
const MOVEMENT_CHECK_FAILED = {
  text: 'Movement rows D15:D19 add up to 3,410,000, but the closing balance in D12 is 3,401,000',
  citations: [...MOVEMENT, XLSX_NAV],
}

export const XLSX_DOCUMENT: DocumentDetail = {
  document: {
    id: XLSX_ID,
    filename: 'Investor_Report_Q3_2026.xlsx',
    media_type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    sha256: 'ba621123cf5cf9721d3b5e9baaa52dc4d7e95a95a1f98344c5eca1dad25eac4a',
    size_bytes: 5701,
    uploaded_at: '2026-12-17T09:01:00+00:00',
    fund_name: 'NORTHVALE GROWTH FUND III, L.P.',
    partner_name: 'Calder Family Office LLC',
    as_of: '2026-09-30',
    fact_count: 7,
    flagged_count: 1,
    reviewed_count: 0,
  },
  findings: [],
  facts: [
    makeFact({
      id: 'fixture-xlsx-commitment',
      document_id: XLSX_ID,
      metric: 'commitment',
      basis: 'point_in_time',
      amount: '5000000',
      as_printed: '5000000',
      citation: COMMITTED,
      confidence: confidence('high', { text: "Label 'Capital committed' matched exactly", citations: [COMMITTED] }, UNFUNDED_CHECK),
    }),
    makeFact({
      id: 'fixture-xlsx-contributions-to-date',
      document_id: XLSX_ID,
      metric: 'contributions',
      basis: 'inception_to_date',
      amount: '3250000',
      as_printed: '3250000',
      citation: PAID_IN,
      confidence: confidence(
        'high',
        { text: "Label 'Paid-in capital' matched exactly (contributions to date)", citations: [PAID_IN] },
        UNFUNDED_CHECK,
      ),
    }),
    makeFact({
      id: 'fixture-xlsx-unfunded',
      document_id: XLSX_ID,
      metric: 'unfunded_commitment',
      basis: 'point_in_time',
      amount: '1750000',
      as_printed: '1750000',
      citation: REMAINING,
      confidence: confidence('high', { text: "Label 'Remaining commitment' matched exactly", citations: [REMAINING] }, UNFUNDED_CHECK),
    }),
    makeFact({
      id: 'fixture-xlsx-distributions-to-date',
      document_id: XLSX_ID,
      metric: 'distributions',
      basis: 'inception_to_date',
      amount: '800000',
      as_printed: '800000',
      citation: RETURNED,
      confidence: confidence(
        'medium',
        { text: "Label 'Capital returned to investor' matched exactly (distributions to date)", citations: [RETURNED] },
        { text: 'No check could be run: the sheet has no history to compare against', citations: [] },
      ),
    }),
    makeFact({
      id: XLSX_NAV_ID,
      document_id: XLSX_ID,
      metric: 'nav',
      basis: 'point_in_time',
      amount: '3401000',
      as_printed: '3401000',
      citation: XLSX_NAV,
      confidence: confidence(
        'medium',
        { text: "Label 'Closing balance' matched exactly", citations: [XLSX_NAV] },
        MOVEMENT_CHECK_FAILED,
      ),
      flags: [
        {
          code: 'cross_document_conflict',
          severity: 'error',
          metric: null,
          message:
            'The capital account statement (Capital_Account_Statement_Q3_2026.pdf, page 1) gives 3,410,000 for the ending ' +
            "balance on 30 Sep 2026. The statement's roll-forward and this sheet's own movement rows both support 3,410,000.",
          citations: [PDF_NAV, XLSX_NAV], // as the service sends it: the other document first, then this one
          related_fact_ids: [PDF_NAV_ID],
        },
        {
          code: 'arithmetic_mismatch',
          severity: 'error',
          metric: null,
          message:
            'Opening balance 3,150,000 + paid-in 250,000 + gain 180,000 − fee 37,500 − returned 132,500 = 3,410,000, ' +
            'but the closing balance in D12 is 3,401,000 (9,000 less).',
          citations: [...MOVEMENT, XLSX_NAV],
          // As the service sends it: the quarter's other figures in the roll-forward.
          related_fact_ids: ['fixture-xlsx-contributions-quarter', 'fixture-xlsx-distributions-quarter'],
        },
      ],
    }),
    makeFact({
      id: 'fixture-xlsx-contributions-quarter',
      document_id: XLSX_ID,
      metric: 'contributions',
      basis: 'period',
      period_start: QUARTER_START,
      amount: '250000',
      as_printed: '250000',
      citation: PAID_IN_QUARTER,
      confidence: confidence(
        'medium',
        { text: "Label 'Paid-in during quarter' matched exactly", citations: [PAID_IN_QUARTER] },
        MOVEMENT_CHECK_FAILED,
      ),
    }),
    makeFact({
      id: 'fixture-xlsx-distributions-quarter',
      document_id: XLSX_ID,
      metric: 'distributions',
      basis: 'period',
      period_start: QUARTER_START,
      amount: '132500',
      as_printed: '-132500',
      citation: RETURNED_QUARTER,
      confidence: confidence(
        'medium',
        { text: "Label 'Returned during quarter' matched exactly", citations: [RETURNED_QUARTER] },
        MOVEMENT_CHECK_FAILED,
      ),
    }),
  ],
}
