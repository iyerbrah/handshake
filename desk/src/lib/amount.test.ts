import { describe, expect, it } from 'vitest'
import { DECIMAL_STRING, formatAmount, parseAmount } from './amount'

describe('formatAmount', () => {
  it('groups thousands', () => {
    expect(formatAmount('3410000')).toBe('3,410,000')
    expect(formatAmount('800000')).toBe('800,000')
    expect(formatAmount('0')).toBe('0')
  })

  it('keeps the fraction as sent', () => {
    expect(formatAmount('217500.5')).toBe('217,500.5')
  })

  it('stays exact beyond what a float can hold', () => {
    // 2^53 is about 9.0e15; a float would round this amount.
    expect(formatAmount('12345678901234567.89')).toBe('12,345,678,901,234,567.89')
  })

  it('shows anything non-canonical as received rather than guessing', () => {
    expect(formatAmount('3,410,000')).toBe('3,410,000')
    expect(formatAmount('-5')).toBe('-5')
  })
})

describe('parseAmount', () => {
  it('turns what a reviewer types into the canonical string', () => {
    expect(parseAmount('3,410,000')).toBe('3410000')
    expect(parseAmount(' 3410000.00 ')).toBe('3410000')
    expect(parseAmount('007')).toBe('7')
    expect(parseAmount('217500.50')).toBe('217500.5')
    expect(parseAmount('0.0')).toBe('0')
    expect(parseAmount('12345678901234567.89')).toBe('12345678901234567.89')
  })

  it('refuses anything that is not a plain non-negative amount', () => {
    for (const bad of ['', '3,4x', '-132500', '(132,500)', '1e6', '1.', '.5', '$100', 'NaN']) {
      expect(parseAmount(bad), bad).toBeNull()
    }
  })

  it('always returns a string the contract accepts', () => {
    for (const input of ['1,000', '00.10', '5000000', '0']) {
      expect(parseAmount(input)).toMatch(DECIMAL_STRING)
    }
  })
})
