// Review order: facts with an error first, then warnings, then the rest.
// Within a group, the document's own order is kept (the service sends facts in
// the order they appear in the document, and Array.prototype.sort is stable).
import type { Fact, Severity } from '../api/types'

const RANK: Record<Severity, number> = { error: 0, warning: 1, info: 2 }
const NO_FLAGS = 3

export function worstSeverity(fact: Pick<Fact, 'flags'>): Severity | null {
  let worst: Severity | null = null
  for (const flag of fact.flags) {
    if (worst === null || RANK[flag.severity] < RANK[worst]) worst = flag.severity
  }
  return worst
}

export function sortForReview<T extends Pick<Fact, 'flags'>>(facts: readonly T[]): T[] {
  const rank = (fact: T) => {
    const worst = worstSeverity(fact)
    return worst === null ? NO_FLAGS : RANK[worst]
  }
  return [...facts].sort((a, b) => rank(a) - rank(b))
}
