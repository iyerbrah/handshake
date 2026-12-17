// Placeholder until slice 3: confirms the route and that the document loads.
import { api } from '../api'
import { LIST_HREF } from '../lib/route'
import { useLoad } from '../lib/useLoad'

export function Review({ documentId }: { documentId: string }) {
  const detail = useLoad(() => api.getDocument(documentId), documentId)
  return (
    <section className="panel">
      <p>
        <a href={LIST_HREF}>← All documents</a>
      </p>
      {detail.status === 'loading' && <p>Loading…</p>}
      {detail.status === 'error' && (
        <p role="alert" className="notice error">
          {detail.message}
        </p>
      )}
      {detail.status === 'ready' && <h2>{detail.data.document.filename}</h2>}
    </section>
  )
}
