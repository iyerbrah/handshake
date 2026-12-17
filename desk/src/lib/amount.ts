// Amounts arrive as canonical decimal strings ("3410000", "217500.5") and are
// handled as text from start to finish. They are never turned into a JS
// number, because a float cannot hold every decimal amount exactly.

/** The contract's DecimalString pattern: no sign, no separators, no leading or trailing zeros. */
export const DECIMAL_STRING = /^(0|[1-9]\d*)(\.\d*[1-9])?$/

/** "3410000" -> "3,410,000"; "217500.5" -> "217,500.5". Anything unexpected is shown as received. */
export function formatAmount(amount: string): string {
  if (!DECIMAL_STRING.test(amount)) return amount
  const [whole = '', fraction] = amount.split('.')
  const grouped = whole.replace(/\B(?=(\d{3})+(?!\d))/g, ',')
  return fraction === undefined ? grouped : `${grouped}.${fraction}`
}

/**
 * What a reviewer typed -> the canonical string the contract expects, or null
 * if it is not a plain non-negative amount. "3,410,000" and "3410000.00" both
 * give "3410000". Signs and brackets are refused: amounts are positive sizes.
 */
export function parseAmount(input: string): string | null {
  const plain = input.trim().replace(/[,\s]/g, '')
  if (!/^\d+(\.\d+)?$/.test(plain)) return null
  const [rawWhole = '', rawFraction = ''] = plain.split('.')
  const whole = rawWhole.replace(/^0+(?=\d)/, '')
  const fraction = rawFraction.replace(/0+$/, '')
  return fraction === '' ? whole : `${whole}.${fraction}`
}
