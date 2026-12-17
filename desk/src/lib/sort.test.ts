import { describe, expect, it } from 'vitest'
import type { Flag, Severity } from '../api/types'
import { sortForReview, worstSeverity } from './sort'

const flag = (severity: Severity): Flag => ({
  code: 'arithmetic_mismatch',
  severity,
  metric: null,
  message: '',
  citations: [],
  related_fact_ids: [],
})
const fact = (name: string, ...severities: Severity[]) => ({ name, flags: severities.map(flag) })

describe('sortForReview', () => {
  it('puts errors first, then warnings, then the rest, keeping document order within each', () => {
    const facts = [fact('a'), fact('b', 'warning'), fact('c', 'info'), fact('d', 'error'), fact('e'), fact('f', 'warning', 'error')]
    expect(sortForReview(facts).map((f) => f.name)).toEqual(['d', 'f', 'b', 'c', 'a', 'e'])
  })

  it('does not reorder the input array', () => {
    const facts = [fact('a'), fact('b', 'error')]
    sortForReview(facts)
    expect(facts.map((f) => f.name)).toEqual(['a', 'b'])
  })
})

describe('worstSeverity', () => {
  it('is null with no flags', () => {
    expect(worstSeverity(fact('a'))).toBeNull()
    expect(worstSeverity(fact('a', 'info', 'warning'))).toBe('warning')
  })
})
