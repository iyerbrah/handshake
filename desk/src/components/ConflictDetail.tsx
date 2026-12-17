import { api } from '../api'
import type { Flag } from '../api/types'
import { documentHref } from '../lib/route'
import { useLoad } from '../lib/useLoad'
import { money } from './FactCard'
import { useReview } from './SourceContext'

/**
 * For a cross-document conflict: the other document's value, side by side.
 * The contract has no GET /facts/{id}, so the other fact is found through the
 * flag: its citation names the other document, and related_fact_ids names the
 * fact in it.
 */
export function ConflictDetail({ flag }: { flag: Flag }) {
  const { documentId, openSource } = useReview()
  const citation = flag.citations.find((c) => c.document_id !== documentId)
  const otherId = citation?.document_id ?? ''
  const other = useLoad(() => api.getDocument(otherId), otherId)
  if (!citation) return null
  if (other.status === 'loading') return <p className="muted">Loading the other document…</p>
  if (other.status === 'error') return <p className="notice error">Could not load the other document: {other.message}</p>

  const fact = other.data.facts.find((f) => flag.related_fact_ids.includes(f.id))
  return (
    <div className="conflict" data-testid="conflict-other">
      <span>
        <a href={documentHref(otherId)}>{other.data.document.filename}</a> says{' '}
        <strong>{fact ? money(fact.current_value) : 'a different value'}</strong>
        {fact && fact.review_status !== 'unreviewed' && <> ({fact.review_status} by a reviewer)</>}
      </span>{' '}
      <button type="button" onClick={() => openSource(citation)}>
        Open its source
      </button>
    </div>
  )
}
