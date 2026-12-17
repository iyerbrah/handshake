import { describe, expect, it } from 'vitest'
import { buildDecision } from './decision'

const fact = { extracted_value: { amount: '3401000', unit: 'USD' } }
const base = { reviewer: 'Ram', amount: '', reason: '' }

describe('buildDecision', () => {
  it('builds an accept, with the note only when there is one', () => {
    expect(buildDecision({ ...base, action: 'accept' }, fact)).toEqual({
      ok: true,
      body: { action: 'accept', reviewer: 'Ram' },
    })
    expect(buildDecision({ ...base, action: 'accept', reason: ' checked ' }, fact)).toEqual({
      ok: true,
      body: { action: 'accept', reviewer: 'Ram', reason: 'checked' },
    })
  })

  it('builds a correction with the canonical amount', () => {
    expect(
      buildDecision({ action: 'correct', reviewer: ' Ram ', amount: '3,410,000', reason: 'Matches the PDF' }, fact),
    ).toEqual({
      ok: true,
      body: { action: 'correct', reviewer: 'Ram', corrected_amount: '3410000', reason: 'Matches the PDF' },
    })
  })

  it('asks for what is missing, in plain words', () => {
    const problem = (input: Parameters<typeof buildDecision>[0]) => {
      const built = buildDecision(input, fact)
      return built.ok ? null : built.problem
    }
    expect(problem({ ...base, action: 'accept', reviewer: '  ' })).toMatch(/your name/)
    expect(problem({ ...base, action: 'correct', amount: '(132,500)', reason: 'x' })).toMatch(/plain number/)
    expect(problem({ ...base, action: 'correct', amount: '3,401,000', reason: 'x' })).toMatch(/use Accept/)
    expect(problem({ ...base, action: 'correct', amount: '3410000', reason: '   ' })).toMatch(/why/)
  })
})
