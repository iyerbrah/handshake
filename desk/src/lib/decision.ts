// Turns what the reviewer entered into the contract's DecisionCreate, or says
// in plain words what is missing. The service checks again; this is so the
// reviewer hears about a mistake before anything is sent.
import type { DecisionCreate, Fact } from '../api/types'
import { formatAmount, parseAmount } from './amount'

export interface DecisionInput {
  action: 'accept' | 'correct'
  reviewer: string
  amount: string // what was typed, e.g. "3,410,000"; ignored for accept
  reason: string
}

export type Built = { ok: true; body: DecisionCreate } | { ok: false; problem: string }

export function buildDecision(input: DecisionInput, fact: Pick<Fact, 'extracted_value'>): Built {
  const reviewer = input.reviewer.trim()
  const reason = input.reason.trim()
  if (!reviewer) return { ok: false, problem: 'Enter your name first, so the decision says who made it.' }

  if (input.action === 'accept') {
    return { ok: true, body: reason ? { action: 'accept', reviewer, reason } : { action: 'accept', reviewer } }
  }

  const amount = parseAmount(input.amount)
  if (amount === null) {
    return {
      ok: false,
      problem:
        'Enter the amount as a plain number, for example 3,410,000. Amounts are sizes, so a distribution printed as (132,500) is 132,500.',
    }
  }
  if (amount === fact.extracted_value.amount) {
    return {
      ok: false,
      problem: `${formatAmount(amount)} is the extracted value. If it is right, use Accept instead.`,
    }
  }
  if (!reason) return { ok: false, problem: 'Say why you changed it. The reason is kept with the decision.' }
  return { ok: true, body: { action: 'correct', reviewer, corrected_amount: amount, reason } }
}
