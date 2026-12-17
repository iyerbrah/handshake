import type { Citation } from '../api/types'
import { citationContext, citationPlace } from '../lib/describe'

/** Where a value came from. Slice 4 makes this open the source panel. */
export function CitationRef({ citation }: { citation: Citation }) {
  return (
    <span className="citation">
      <strong>{citationPlace(citation)}</strong> <span className="muted">{citationContext(citation)}</span>
    </span>
  )
}
