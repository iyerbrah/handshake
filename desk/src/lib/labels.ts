// Client wording for everything the contract names with a code. Each table is
// a Record over the generated enum, so when the contract adds a metric, basis
// or flag, tsc fails here until the desk has a label for it.
import type { Basis, Fact, FlagCode, Metric } from '../api/types'

export const METRIC_LABELS: Record<Metric, string> = {
  commitment: 'Total commitment',
  contributions: 'Capital contributions',
  distributions: 'Distributions',
  nav: 'Ending balance (NAV)',
  unfunded_commitment: 'Unfunded commitment',
}

export const BASIS_LABELS: Record<Basis, string> = {
  period: 'for the period',
  inception_to_date: 'to date',
  point_in_time: 'balance on date',
}

export const FLAG_LABELS: Record<FlagCode, string> = {
  cross_document_conflict: 'Documents disagree',
  arithmetic_mismatch: "Figures don't add up",
  scale_converted: 'Converted from thousands',
  instruction_like_text: 'Text addressed to software (not followed)',
  unrecognised_label: 'Unrecognised label',
  metric_not_found: 'Figure not found',
  llm_proposed: 'Proposed by AI fallback: needs a person',
}

/**
 * "Capital contributions (for the period)", "Ending balance (NAV)". Balances
 * need no suffix. Whole-fund figures say so in their own title, so a card read
 * on its own can never pass for the partner's figure.
 */
export function factLabel(fact: Pick<Fact, 'metric' | 'basis' | 'entity_level'>): string {
  const metric = METRIC_LABELS[fact.metric]
  const label = fact.basis === 'point_in_time' ? metric : `${metric} (${BASIS_LABELS[fact.basis]})`
  return fact.entity_level === 'fund' ? `Whole fund: ${label}` : label
}
