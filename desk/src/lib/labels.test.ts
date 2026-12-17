import { describe, expect, it } from 'vitest'
import { factLabel } from './labels'

describe('factLabel', () => {
  it('uses client wording and says what time the figure covers', () => {
    expect(factLabel({ metric: 'nav', basis: 'point_in_time', entity_level: 'partner' })).toBe('Ending balance (NAV)')
    expect(factLabel({ metric: 'contributions', basis: 'period', entity_level: 'partner' })).toBe(
      'Capital contributions (for the period)',
    )
    expect(factLabel({ metric: 'distributions', basis: 'inception_to_date', entity_level: 'partner' })).toBe(
      'Distributions (to date)',
    )
  })

  it('never lets a whole-fund figure read like the partner one', () => {
    expect(factLabel({ metric: 'nav', basis: 'point_in_time', entity_level: 'fund' })).toBe('Whole fund: Ending balance (NAV)')
  })
})
