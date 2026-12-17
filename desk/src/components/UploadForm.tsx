import { useState, type FormEvent } from 'react'
import { api, type UploadResult } from '../api'
import { errorMessage } from '../lib/errors'
import { formatTimestamp } from '../lib/dates'
import { attentionText, countOf } from '../lib/describe'
import { documentHref } from '../lib/route'

type Outcome = { kind: 'done'; result: UploadResult } | { kind: 'failed'; message: string }

export function UploadForm({ onUploaded }: { onUploaded: () => void }) {
  const [file, setFile] = useState<File | null>(null)
  const [busy, setBusy] = useState(false)
  const [outcome, setOutcome] = useState<Outcome | null>(null)

  async function submit(event: FormEvent) {
    event.preventDefault()
    if (!file) return
    setBusy(true)
    setOutcome(null)
    try {
      const result = await api.uploadDocument(file)
      setOutcome({ kind: 'done', result })
      onUploaded()
    } catch (error) {
      setOutcome({ kind: 'failed', message: errorMessage(error) })
    } finally {
      setBusy(false)
    }
  }

  return (
    <section className="panel">
      <h2>Upload a statement</h2>
      <form onSubmit={submit} className="upload">
        <label htmlFor="statement-file">Statement file (PDF or XLSX, up to 10 MB)</label>
        <input
          id="statement-file"
          type="file"
          accept=".pdf,.xlsx,application/pdf,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
          onChange={(e) => setFile(e.target.files?.[0] ?? null)}
        />
        <button type="submit" disabled={!file || busy}>
          {busy ? 'Extracting…' : 'Upload and extract'}
        </button>
      </form>
      {outcome && <UploadNotice outcome={outcome} />}
    </section>
  )
}

function UploadNotice({ outcome }: { outcome: Outcome }) {
  if (outcome.kind === 'failed') {
    return (
      <p role="alert" className="notice error">
        Upload failed: {outcome.message}
      </p>
    )
  }
  const { document } = outcome.result.detail
  const open = <a href={documentHref(document.id)}>Open the review</a>
  if (outcome.result.alreadyUploaded) {
    return (
      <p role="status" className="notice">
        This exact file was already uploaded on {formatTimestamp(document.uploaded_at)}, so nothing new was created. Its
        earlier review, with any decisions already made, is unchanged. {open}
      </p>
    )
  }
  return (
    <p role="status" className="notice ok">
      Extracted {countOf(document.fact_count, 'figure')} from {document.filename}. {attentionText(document.flagged_count)}{' '}
      {open}
    </p>
  )
}
