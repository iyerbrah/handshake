import { describe, expect, it } from 'vitest'
import { attentionText, citationContext, citationPlace, countOf, periodText } from './describe'
import { PDF_NAV, XLSX_NAV } from '../fixtures/citations'

describe('wording', () => {
  it('agrees in number', () => {
    expect(attentionText(0)).toBe('None are flagged.')
    expect(attentionText(1)).toBe('1 needs attention.')
    expect(attentionText(3)).toBe('3 need attention.')
    expect(countOf(1, 'figure')).toBe('1 figure')
    expect(countOf(10, 'figure')).toBe('10 figures')
  })

  it('says what time a figure covers', () => {
    expect(periodText({ basis: 'period', period_start: '2026-07-01', as_of: '2026-09-30' })).toBe(
      'For 1 Jul 2026 – 30 Sep 2026',
    )
    expect(periodText({ basis: 'inception_to_date', period_start: null, as_of: '2026-09-30' })).toBe(
      'Since the fund started, to 30 Sep 2026',
    )
    expect(periodText({ basis: 'point_in_time', period_start: null, as_of: '2026-09-30' })).toBe('Balance on 30 Sep 2026')
  })

  it('names where a citation points', () => {
    expect(citationPlace(PDF_NAV)).toBe('Page 1')
    expect(citationContext(PDF_NAV)).toBe('Ending capital account balance, 30 September 2026 3,410,000')
    expect(citationPlace(XLSX_NAV)).toBe('Investor Statement · D12')
    expect(citationContext(XLSX_NAV)).toBe('label "Closing balance" in A12')
  })
})
