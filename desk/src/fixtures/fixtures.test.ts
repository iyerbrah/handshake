// tsc already proves the fixtures have the contract's shape. These tests check
// what a type cannot: amount spelling, ids that must point somewhere real, and
// that the fixtures say what the ground-truth table says.
import { describe, expect, it } from 'vitest'
import type { Citation, DocumentDetail, Fact } from '../api/types'
import { DECIMAL_STRING } from '../lib/amount'
import { FIXTURE_DOCUMENTS, FIXTURE_SHEETS } from '.'
import { PDF_ID, XLSX_ID } from './build'

const allFacts = FIXTURE_DOCUMENTS.flatMap((d) => d.facts)
const factById = new Map(allFacts.map((f) => [f.id, f]))
const docById = new Map(FIXTURE_DOCUMENTS.map((d) => [d.document.id, d]))

function citationsOf(detail: DocumentDetail): Citation[] {
  return [
    ...detail.findings.flatMap((f) => f.citations),
    ...detail.facts.flatMap((fact) => [
      fact.citation,
      ...fact.confidence.reasons.flatMap((r) => r.citations),
      ...fact.flags.flatMap((f) => f.citations),
    ]),
  ]
}

const partner = (documentId: string, metric: Fact['metric'], basis: Fact['basis']) =>
  allFacts.find((f) => f.document_id === documentId && f.metric === metric && f.basis === basis && f.entity_level === 'partner')

describe('fixtures', () => {
  it('spell every amount the way the contract requires', () => {
    for (const fact of allFacts) {
      expect(fact.extracted_value.amount, fact.id).toMatch(DECIMAL_STRING)
      expect(fact.current_value.amount, fact.id).toMatch(DECIMAL_STRING)
    }
  })

  it('give every fact the id of the document it sits in, and unique ids', () => {
    for (const detail of FIXTURE_DOCUMENTS) {
      for (const fact of detail.facts) expect(fact.document_id).toBe(detail.document.id)
    }
    expect(factById.size).toBe(allFacts.length)
  })

  it('point every citation at a real document, and every XLSX citation at real cells', () => {
    for (const detail of FIXTURE_DOCUMENTS) {
      for (const c of citationsOf(detail)) {
        expect(docById.has(c.document_id), c.document_id).toBe(true)
        if (c.kind === 'xlsx') {
          const cells = FIXTURE_SHEETS[c.document_id]?.[c.sheet]?.rows.flat() ?? []
          expect(cells.find((cell) => cell.ref === c.cell)?.value, c.cell).not.toBeNull()
          expect(cells.find((cell) => cell.ref === c.label_cell)?.value, c.label_cell).toBe(c.label_text)
        }
      }
    }
  })

  it('point every related fact id at a real fact', () => {
    for (const detail of FIXTURE_DOCUMENTS) {
      for (const f of [...detail.findings, ...detail.facts.flatMap((fact) => fact.flags)]) {
        for (const id of f.related_fact_ids) expect(factById.has(id), id).toBe(true)
      }
    }
  })

  it('keep the summary counts in step with the facts', () => {
    for (const { document, facts } of FIXTURE_DOCUMENTS) {
      expect(document.fact_count).toBe(facts.length)
      const flagged = facts.filter((f) => f.flags.some((flag) => flag.severity !== 'info')).length
      expect(document.flagged_count).toBe(flagged)
    }
  })

  it('carry the NAV conflict: 3,410,000 in the PDF, 3,401,000 in the XLSX, each citing the other', () => {
    const pdfNav = partner(PDF_ID, 'nav', 'point_in_time')!
    const xlsxNav = partner(XLSX_ID, 'nav', 'point_in_time')!
    expect(pdfNav.extracted_value.amount).toBe('3410000')
    expect(xlsxNav.extracted_value.amount).toBe('3401000')
    const conflict = xlsxNav.flags.find((f) => f.code === 'cross_document_conflict')!
    expect(conflict.related_fact_ids).toEqual([pdfNav.id])
    expect(conflict.citations[0]?.document_id).toBe(PDF_ID)
    expect(xlsxNav.flags.map((f) => f.code)).toContain('arithmetic_mismatch')
    expect(pdfNav.flags.find((f) => f.code === 'cross_document_conflict')?.related_fact_ids).toEqual([xlsxNav.id])
  })

  it('flag the page-2 note as a document finding', () => {
    const finding = docById.get(PDF_ID)!.findings.find((f) => f.code === 'instruction_like_text')!
    expect(finding.citations.every((c) => c.kind === 'pdf' && c.page === 2)).toBe(true)
  })

  it('keep fund-wide figures apart from the partner, and never as the partner NAV', () => {
    const fund = allFacts.filter((f) => f.entity_level === 'fund').map((f) => f.extracted_value.amount)
    expect(fund.sort()).toEqual(['162500000', '170500000', '250000000'])
    expect(partner(PDF_ID, 'nav', 'point_in_time')?.extracted_value.amount).toBe('3410000')
  })

  it('match the ground-truth table for both documents', () => {
    const expected: [Fact['metric'], Fact['basis'], string][] = [
      ['commitment', 'point_in_time', '5000000'],
      ['contributions', 'inception_to_date', '3250000'],
      ['unfunded_commitment', 'point_in_time', '1750000'],
      ['distributions', 'inception_to_date', '800000'],
      ['contributions', 'period', '250000'],
      ['distributions', 'period', '132500'],
    ]
    for (const documentId of [PDF_ID, XLSX_ID]) {
      for (const [metric, basis, amount] of expected) {
        expect(partner(documentId, metric, basis)?.extracted_value.amount, `${documentId} ${metric} ${basis}`).toBe(amount)
      }
    }
  })
})
