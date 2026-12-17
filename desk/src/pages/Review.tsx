import { useState } from 'react'
import { api } from '../api'
import type { Citation, DocumentDetail } from '../api/types'
import { FactCard } from '../components/FactCard'
import { FlagList } from '../components/FlagList'
import { ReviewContext } from '../components/SourceContext'
import { SourcePanel } from '../components/SourcePanel'
import { formatDate } from '../lib/dates'
import { attentionText, countOf } from '../lib/describe'
import { LIST_HREF } from '../lib/route'
import { sortForReview, worstSeverity } from '../lib/sort'
import { useLoad } from '../lib/useLoad'

export function Review({ documentId }: { documentId: string }) {
  const detail = useLoad(() => api.getDocument(documentId), documentId)
  return (
    <>
      <p>
        <a href={LIST_HREF}>← All documents</a>
      </p>
      {detail.status === 'loading' && <p>Loading…</p>}
      {detail.status === 'error' && (
        <p role="alert" className="notice error">
          {detail.message}
        </p>
      )}
      {detail.status === 'ready' && <ReviewBody detail={detail.data} />}
    </>
  )
}

function ReviewBody({ detail }: { detail: DocumentDetail }) {
  // The citation whose source is open beside the figures, if any.
  const [source, setSource] = useState<Citation | null>(null)
  return (
    <ReviewContext.Provider value={{ documentId: detail.document.id, openSource: setSource }}>
      <div className={source ? 'review with-source' : 'review'}>
        <div>
          <ReviewFigures detail={detail} />
        </div>
        {source && <SourcePanel citation={source} onClose={() => setSource(null)} />}
      </div>
    </ReviewContext.Provider>
  )
}

function ReviewFigures({ detail }: { detail: DocumentDetail }) {
  const { document, findings, facts } = detail
  // The service sends facts in document order; the desk puts doubtful ones first.
  const partnerFacts = sortForReview(facts.filter((f) => f.entity_level === 'partner'))
  const fundFacts = facts.filter((f) => f.entity_level === 'fund')

  return (
    <>
      <section className="panel">
        <h2>{document.filename}</h2>
        <p className="meta">
          {document.fund_name ?? 'Fund not found'} · {document.partner_name ?? 'Partner not found'} ·{' '}
          {document.as_of ? `figures as of ${formatDate(document.as_of)}` : 'as-of date not found'}
        </p>
        <p>
          {countOf(document.fact_count, 'figure')}. {attentionText(document.flagged_count)} {document.reviewed_count}{' '}
          reviewed.
        </p>
      </section>

      {findings.length > 0 && (
        <section className={`panel findings ${worstSeverity({ flags: findings }) ?? ''}`} aria-label="Document findings">
          <h2>About this document</h2>
          <FlagList flags={findings} />
        </section>
      )}

      <section aria-label="Partner figures">
        <h2 className="section-title">Partner's figures</h2>
        {partnerFacts.length === 0 && <p>No partner figures were found in this document.</p>}
        {partnerFacts.map((fact) => (
          <FactCard key={fact.id} fact={fact} />
        ))}
      </section>

      {fundFacts.length > 0 && (
        <section aria-label="Fund-wide figures" className="context-only">
          <h2 className="section-title">Context only: whole-fund figures</h2>
          <p className="muted">
            These describe the fund as a whole, not this partner. They are shown so you can see they were recognised
            and kept apart. They are never the partner's own figures.
          </p>
          {fundFacts.map((fact) => (
            <FactCard key={fact.id} fact={fact} />
          ))}
        </section>
      )}
    </>
  )
}
