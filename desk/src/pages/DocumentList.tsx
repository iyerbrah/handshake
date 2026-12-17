import { useState } from 'react'
import { api } from '../api'
import type { DocumentSummary } from '../api/types'
import { UploadForm } from '../components/UploadForm'
import { formatDate, formatTimestamp } from '../lib/dates'
import { documentHref } from '../lib/route'
import { useLoad } from '../lib/useLoad'

export function DocumentList() {
  const [reloads, setReloads] = useState(0)
  const documents = useLoad(() => api.listDocuments(), String(reloads))

  return (
    <>
      <UploadForm onUploaded={() => setReloads((n) => n + 1)} />
      <section className="panel">
        <h2>Documents</h2>
        {documents.status === 'loading' && <p>Loading…</p>}
        {documents.status === 'error' && (
          <p role="alert" className="notice error">
            Could not load the documents: {documents.message}
          </p>
        )}
        {documents.status === 'ready' && <DocumentTable documents={documents.data} />}
      </section>
    </>
  )
}

function DocumentTable({ documents }: { documents: DocumentSummary[] }) {
  if (documents.length === 0) {
    return <p>No documents yet. Upload a capital account statement (PDF) or an investor report (XLSX).</p>
  }
  return (
    <table>
      <thead>
        <tr>
          <th>File</th>
          <th>Fund</th>
          <th>Partner</th>
          <th>Figures as of</th>
          <th className="num">Figures</th>
          <th className="num">Need attention</th>
          <th className="num">Reviewed</th>
          <th>Uploaded</th>
        </tr>
      </thead>
      <tbody>
        {documents.map((d) => (
          <tr key={d.id}>
            <td>
              <a href={documentHref(d.id)}>{d.filename}</a>
            </td>
            <td>{d.fund_name ?? <em>not found</em>}</td>
            <td>{d.partner_name ?? <em>not found</em>}</td>
            <td>{d.as_of ? formatDate(d.as_of) : <em>not found</em>}</td>
            <td className="num">{d.fact_count}</td>
            <td className={d.flagged_count > 0 ? 'num attention' : 'num'}>{d.flagged_count}</td>
            <td className="num">
              {d.reviewed_count} of {d.fact_count}
            </td>
            <td>{formatTimestamp(d.uploaded_at)}</td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}
