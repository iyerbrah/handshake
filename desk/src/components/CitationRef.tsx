import type { Citation } from '../api/types'
import { citationContext, citationPlace } from '../lib/describe'
import { useReview } from './SourceContext'

/** Where a value came from. Click to see it highlighted in its document. */
export function CitationRef({ citation }: { citation: Citation }) {
  const { documentId, openSource } = useReview()
  const elsewhere = citation.document_id !== documentId
  return (
    <button type="button" className="citation" onClick={() => openSource(citation)} title="Show in the source">
      <strong>
        {elsewhere && 'Other document, '}
        {citationPlace(citation)}
      </strong>{' '}
      <span className="muted">{citationContext(citation)}</span>
    </button>
  )
}
