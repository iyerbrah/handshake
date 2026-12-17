import { describe, expect, it } from 'vitest'
import { ApiError } from './api'
import { createFixtureApi } from './fixtureClient'

const XLSX_NAV = 'fixture-xlsx-nav'

describe('fixture api', () => {
  it('appends a correction, keeps the extracted value, and derives the current value', async () => {
    const api = createFixtureApi()
    const fact = await api.createDecision(XLSX_NAV, {
      action: 'correct',
      reviewer: 'Ram',
      corrected_amount: '3410000',
      reason: 'Movement rows and the PDF both give 3,410,000',
    })
    expect(fact.extracted_value.amount).toBe('3401000')
    expect(fact.current_value.amount).toBe('3410000')
    expect(fact.review_status).toBe('corrected')

    await api.createDecision(XLSX_NAV, { action: 'accept', reviewer: 'Ram' })
    const history = await api.listDecisions(XLSX_NAV)
    expect(history.map((d) => d.action)).toEqual(['correct', 'accept'])

    // The latest decision wins: accept goes back to the extracted value.
    const detail = await api.getDocument('fixture-xlsx')
    const stored = detail.facts.find((f) => f.id === XLSX_NAV)!
    expect(stored.current_value.amount).toBe('3401000')
    expect(stored.review_status).toBe('accepted')
    expect(detail.document.reviewed_count).toBe(1)
  })

  it('refuses a correction without a reason, as the contract does', async () => {
    const api = createFixtureApi()
    await expect(
      api.createDecision(XLSX_NAV, { action: 'correct', reviewer: 'Ram', corrected_amount: '1', reason: '' }),
    ).rejects.toBeInstanceOf(ApiError)
  })

  it('does not let one copy change another', async () => {
    const api = createFixtureApi()
    const first = await api.getDocument('fixture-xlsx')
    first.facts[0]!.current_value.amount = '1'
    const again = await api.getDocument('fixture-xlsx')
    expect(again.facts[0]!.current_value.amount).toBe('5000000')
  })
})
