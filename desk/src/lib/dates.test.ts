import { describe, expect, it } from 'vitest'
import { formatDate } from './dates'

describe('formatDate', () => {
  it('shows ISO dates the way the documents print them', () => {
    expect(formatDate('2026-09-30')).toBe('30 Sep 2026')
    expect(formatDate('2026-07-01')).toBe('1 Jul 2026')
  })

  it('shows anything unexpected as received', () => {
    expect(formatDate('2026-13-01')).toBe('2026-13-01')
    expect(formatDate('30/09/2026')).toBe('30/09/2026')
  })
})
