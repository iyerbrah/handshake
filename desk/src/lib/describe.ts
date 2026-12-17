// Plain-English wording for what the contract sends as codes and structures.
import type { Citation, Confidence, Fact, Severity } from '../api/types'
import { formatDate } from './dates'

/** "1 figure", "10 figures". */
export function countOf(n: number, noun: string): string {
  return `${n} ${noun}${n === 1 ? '' : 's'}`
}

/** "None are flagged.", "1 needs attention.", "3 need attention." */
export function attentionText(flagged: number): string {
  if (flagged === 0) return 'None are flagged.'
  return `${flagged} ${flagged === 1 ? 'needs' : 'need'} attention.`
}

/** What span of time a figure covers, in the reviewer's words. */
export function periodText(fact: Pick<Fact, 'basis' | 'as_of' | 'period_start'>): string {
  const end = formatDate(fact.as_of)
  switch (fact.basis) {
    case 'period':
      return fact.period_start ? `For ${formatDate(fact.period_start)} – ${end}` : `For the period to ${end}`
    case 'inception_to_date':
      return `Since the fund started, to ${end}`
    case 'point_in_time':
      return `Balance on ${end}`
  }
}

/** Where a citation points, short enough for a link: "Page 1", "Investor Statement · D12". */
export function citationPlace(citation: Citation): string {
  return citation.kind === 'pdf' ? `Page ${citation.page}` : `${citation.sheet} · ${citation.cell}`
}

/** What the reviewer will find there: the printed line, or the cell's label. */
export function citationContext(citation: Citation): string {
  return citation.kind === 'pdf' ? citation.line_text : `label "${citation.label_text}" in ${citation.label_cell}`
}

export const SEVERITY_TEXT: Record<Severity, string> = {
  error: 'Must be resolved by a person',
  warning: 'Should be checked',
  info: 'For awareness',
}

export const CONFIDENCE_TEXT: Record<Confidence['level'], string> = {
  high: 'High confidence',
  medium: 'Medium confidence',
  low: 'Low confidence',
}

/** "Printed in thousands" note for scaled figures, or null. */
export function scaleText(scale: Fact['scale']): string | null {
  if (scale === 1000) return 'printed in thousands'
  if (scale === 1000000) return 'printed in millions'
  return null
}
