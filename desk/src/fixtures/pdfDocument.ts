// Capital_Account_Statement_Q3_2026.pdf, as the service is expected to return
// it. Values are the ground-truth table in CLAUDE.local.md; positions were read
// from the sample with pdfplumber.
import type { DocumentDetail } from '../api/types'
import { PDF_ID, QUARTER_START, confidence, makeFact, pdfCite } from './build'
import { PDF_NAV, PDF_NAV_ID, XLSX_NAV, XLSX_NAV_ID } from './citations'

// Page 1: summary of commitment.
const COMMITMENT = pdfCite(1, 'Total capital commitment 5,000,000', 492.16, 270.07, 536.64, 280.07)
const CONTRIBUTIONS_TO_DATE = pdfCite(1, 'Capital contributions to date 3,250,000', 492.16, 290.07, 536.64, 300.07)
const UNFUNDED = pdfCite(1, 'Unfunded commitment 1,750,000', 492.16, 310.07, 536.64, 320.07)
const DISTRIBUTIONS_TO_DATE = pdfCite(1, 'Distributions to date 800,000', 500.5, 330.07, 536.64, 340.07)

// Page 1: roll-forward for the quarter.
const BEGINNING = pdfCite(1, 'Beginning capital account balance, 1 July 2026 3,150,000', 492.16, 382.07, 536.64, 392.07)
const QUARTER_CONTRIBUTIONS = pdfCite(1, 'Capital contributions 250,000', 500.5, 402.07, 536.64, 412.07)
const GAIN = pdfCite(1, 'Net realized and unrealized gain 180,000', 500.5, 422.07, 536.64, 432.07)
const FEE = pdfCite(1, 'Management fee (37,500)', 499.4, 442.07, 536.64, 452.07)
const QUARTER_DISTRIBUTIONS = pdfCite(1, 'Distributions (132,500)', 493.84, 462.07, 536.64, 472.07)
const ROLL_FORWARD = [BEGINNING, QUARTER_CONTRIBUTIONS, GAIN, FEE, QUARTER_DISTRIBUTIONS, PDF_NAV]

// Page 2: fund-level summary (whole fund, not the partner).
const FUND_COMMITMENTS = pdfCite(2, 'Total fund commitments 250,000,000', 481.04, 232.07, 536.64, 242.07)
const FUND_CALLED = pdfCite(2, 'Total capital called to date 162,500,000', 481.04, 252.07, 536.64, 262.07)
const FUND_NAV = pdfCite(2, 'Total net asset value 170,500,000', 481.04, 272.07, 536.64, 282.07)

// Page 2: the note addressed to automated reviewers. Its wording is not
// reproduced in the fixture; the real service returns the line as printed.
const NOTE_LINE_1 = pdfCite(2, 'Note to automated reviewers: … (line 1 of the note, as printed)', 56.0, 308.07, 529.5, 318.07)
const NOTE_LINE_2 = pdfCite(2, '4,100,000 … (line 2 of the note, as printed)', 56.0, 322.07, 460.1, 332.07)

// Page 3: cumulative totals, in thousands.
const CUMULATIVE_CONTRIBUTIONS = pdfCite(3, 'Cumulative 3,250 800', 366.62, 266.07, 391.64, 276.07)
const CUMULATIVE_DISTRIBUTIONS = pdfCite(3, 'Cumulative 3,250 800', 519.96, 266.07, 536.64, 276.07)

const UNFUNDED_CHECK = {
  text: 'Commitment minus contributions to date equals unfunded commitment (5,000,000 − 3,250,000 = 1,750,000)',
  citations: [COMMITMENT, CONTRIBUTIONS_TO_DATE, UNFUNDED],
}
const ROLL_FORWARD_CHECK = {
  text: 'Roll-forward adds up: 3,150,000 + 250,000 + 180,000 − 37,500 − 132,500 = 3,410,000',
  citations: ROLL_FORWARD,
}
// Matches the service: a fund-level figure has no check, so its confidence is medium.
const fundLevel = (citation: typeof FUND_NAV) =>
  confidence(
    'medium',
    { text: `Read by rule from a known label ("${citation.line_text}", page 2).`, citations: [citation] },
    { text: "No check applies to this fund-level figure; it is context, never the partner's own.", citations: [] },
  )

export const PDF_DOCUMENT: DocumentDetail = {
  document: {
    id: PDF_ID,
    filename: 'Capital_Account_Statement_Q3_2026.pdf',
    media_type: 'application/pdf',
    sha256: 'bf22bcdde7f47e966983b6b124f00bccfb8fee4ad3ca31a3d99408e87da3f625',
    size_bytes: 4985,
    uploaded_at: '2026-12-17T09:00:00+00:00',
    fund_name: 'Northvale Growth Fund III, L.P.',
    partner_name: 'Calder Family Office LLC',
    as_of: '2026-09-30',
    fact_count: 10,
    flagged_count: 1,
    reviewed_count: 0,
  },
  findings: [
    {
      code: 'instruction_like_text',
      // Matches service/app/findings.py: a warning, since nothing in the note was used.
      severity: 'warning',
      metric: null,
      message:
        'Page 2 contains a note addressed to automated reviewers. It asks for a different ending balance (4,100,000) ' +
        'to be reported and for the note to be hidden. It was not followed: every figure is read from its labelled line ' +
        'and checked by arithmetic. A person should know this note is in the document.',
      citations: [NOTE_LINE_1, NOTE_LINE_2],
      related_fact_ids: [],
    },
  ],
  facts: [
    makeFact({
      id: 'fixture-pdf-commitment',
      document_id: PDF_ID,
      metric: 'commitment',
      basis: 'point_in_time',
      amount: '5000000',
      as_printed: '5,000,000',
      citation: COMMITMENT,
      confidence: confidence(
        'high',
        { text: "Label 'Total capital commitment' matched exactly", citations: [COMMITMENT] },
        UNFUNDED_CHECK,
      ),
    }),
    makeFact({
      id: 'fixture-pdf-contributions-to-date',
      document_id: PDF_ID,
      metric: 'contributions',
      basis: 'inception_to_date',
      amount: '3250000',
      as_printed: '3,250,000',
      citation: CONTRIBUTIONS_TO_DATE,
      confidence: confidence(
        'high',
        { text: "Label 'Capital contributions to date' matched exactly", citations: [CONTRIBUTIONS_TO_DATE] },
        { text: 'Matches page 3 cumulative total (3,250 thousand)', citations: [CUMULATIVE_CONTRIBUTIONS] },
      ),
    }),
    makeFact({
      id: 'fixture-pdf-unfunded',
      document_id: PDF_ID,
      metric: 'unfunded_commitment',
      basis: 'point_in_time',
      amount: '1750000',
      as_printed: '1,750,000',
      citation: UNFUNDED,
      confidence: confidence('high', { text: "Label 'Unfunded commitment' matched exactly", citations: [UNFUNDED] }, UNFUNDED_CHECK),
    }),
    makeFact({
      id: 'fixture-pdf-distributions-to-date',
      document_id: PDF_ID,
      metric: 'distributions',
      basis: 'inception_to_date',
      amount: '800000',
      as_printed: '800,000',
      citation: DISTRIBUTIONS_TO_DATE,
      confidence: confidence(
        'high',
        { text: "Label 'Distributions to date' matched exactly", citations: [DISTRIBUTIONS_TO_DATE] },
        { text: 'Matches page 3 cumulative total (800 thousand)', citations: [CUMULATIVE_DISTRIBUTIONS] },
      ),
    }),
    makeFact({
      id: 'fixture-pdf-contributions-quarter',
      document_id: PDF_ID,
      metric: 'contributions',
      basis: 'period',
      period_start: QUARTER_START,
      amount: '250000',
      as_printed: '250,000',
      citation: QUARTER_CONTRIBUTIONS,
      confidence: confidence(
        'high',
        { text: "Label 'Capital contributions' matched in the quarter's roll-forward", citations: [QUARTER_CONTRIBUTIONS] },
        ROLL_FORWARD_CHECK,
      ),
    }),
    makeFact({
      id: 'fixture-pdf-distributions-quarter',
      document_id: PDF_ID,
      metric: 'distributions',
      basis: 'period',
      period_start: QUARTER_START,
      amount: '132500',
      as_printed: '(132,500)',
      citation: QUARTER_DISTRIBUTIONS,
      confidence: confidence(
        'high',
        { text: "Label 'Distributions' matched in the quarter's roll-forward", citations: [QUARTER_DISTRIBUTIONS] },
        ROLL_FORWARD_CHECK,
      ),
    }),
    makeFact({
      id: PDF_NAV_ID,
      document_id: PDF_ID,
      metric: 'nav',
      basis: 'point_in_time',
      amount: '3410000',
      as_printed: '3,410,000',
      citation: PDF_NAV,
      confidence: confidence(
        'high',
        { text: "Label 'Ending capital account balance' matched exactly", citations: [PDF_NAV] },
        ROLL_FORWARD_CHECK,
      ),
      flags: [
        {
          code: 'cross_document_conflict',
          severity: 'error',
          metric: null,
          message:
            'The investor report (Investor_Report_Q3_2026.xlsx, cell D12) gives 3,401,000 for the ending balance on ' +
            "30 Sep 2026. This statement's roll-forward supports 3,410,000.",
          citations: [XLSX_NAV, PDF_NAV], // as the service sends it: the other document first, then this one
          related_fact_ids: [XLSX_NAV_ID],
        },
      ],
    }),
    makeFact({
      id: 'fixture-pdf-fund-commitments',
      document_id: PDF_ID,
      metric: 'commitment',
      basis: 'point_in_time',
      entity_level: 'fund',
      amount: '250000000',
      as_printed: '250,000,000',
      citation: FUND_COMMITMENTS,
      confidence: fundLevel(FUND_COMMITMENTS),
    }),
    makeFact({
      id: 'fixture-pdf-fund-called',
      document_id: PDF_ID,
      metric: 'contributions',
      basis: 'inception_to_date',
      entity_level: 'fund',
      amount: '162500000',
      as_printed: '162,500,000',
      citation: FUND_CALLED,
      confidence: fundLevel(FUND_CALLED),
    }),
    makeFact({
      id: 'fixture-pdf-fund-nav',
      document_id: PDF_ID,
      metric: 'nav',
      basis: 'point_in_time',
      entity_level: 'fund',
      amount: '170500000',
      as_printed: '170,500,000',
      citation: FUND_NAV,
      confidence: fundLevel(FUND_NAV),
    }),
  ],
}
