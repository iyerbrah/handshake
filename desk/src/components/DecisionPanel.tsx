import { useId, useState, type FormEvent } from 'react'
import { api } from '../api'
import type { Decision, Fact } from '../api/types'
import { formatTimestamp } from '../lib/dates'
import { buildDecision } from '../lib/decision'
import { errorMessage } from '../lib/errors'
import { useLoad } from '../lib/useLoad'
import { money } from './FactCard'
import { useReview } from './SourceContext'

type Mode = 'idle' | 'accept' | 'correct'

/** Accept or correct one figure, then show what the service stored and the full history. */
export function DecisionPanel({ fact }: { fact: Fact }) {
  const { reviewer, refresh } = useReview()
  const [mode, setMode] = useState<Mode>('idle')
  const [amount, setAmount] = useState('')
  const [reason, setReason] = useState('')
  const [busy, setBusy] = useState(false)
  const [problem, setProblem] = useState<string | null>(null)
  const [saved, setSaved] = useState(false)
  const amountId = useId()
  const reasonId = useId()

  function start(next: Mode) {
    setMode(next)
    setAmount('')
    setReason('')
    setProblem(null)
    setSaved(false)
  }

  async function submit(event: FormEvent) {
    event.preventDefault()
    if (mode === 'idle') return
    const built = buildDecision({ action: mode, reviewer, amount, reason }, fact)
    if (!built.ok) {
      setProblem(built.problem)
      return
    }
    setBusy(true)
    setProblem(null)
    try {
      await api.createDecision(fact.id, built.body)
      // Show what the service stored, not what was sent: re-fetch the document.
      refresh()
      setMode('idle')
      setSaved(true)
    } catch (error) {
      setProblem(errorMessage(error))
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="decision">
      {fact.latest_decision && <StoredDecision decision={fact.latest_decision} />}
      {saved && (
        <p role="status" className="notice ok">
          Saved. The figure above is now shown as the service stores it.
        </p>
      )}

      {mode === 'idle' ? (
        <div className="decision-buttons">
          <button type="button" onClick={() => start('accept')}>
            Accept
          </button>
          <button type="button" onClick={() => start('correct')}>
            Correct
          </button>
        </div>
      ) : (
        <form onSubmit={submit} className="decision-form" aria-label={mode === 'accept' ? 'Accept' : 'Correct'}>
          {mode === 'accept' ? (
            <p>
              Confirm that {money(fact.extracted_value)} is right
              {fact.review_status === 'corrected' && ' (this replaces the earlier correction)'}.
            </p>
          ) : (
            <div>
              <label htmlFor={amountId}>Corrected amount ({fact.extracted_value.unit})</label>{' '}
              <input
                id={amountId}
                value={amount}
                onChange={(e) => setAmount(e.target.value)}
                inputMode="decimal"
                placeholder={`extracted: ${money(fact.extracted_value)}`}
                autoFocus
              />
            </div>
          )}
          <div>
            <label htmlFor={reasonId}>{mode === 'accept' ? 'Note (optional)' : 'Reason (required)'}</label>{' '}
            <input id={reasonId} value={reason} onChange={(e) => setReason(e.target.value)} size={50} />
          </div>
          <div className="decision-buttons">
            <button type="submit" disabled={busy}>
              {busy ? 'Saving…' : mode === 'accept' ? 'Save accept' : 'Save correction'}
            </button>
            <button type="button" onClick={() => start('idle')} disabled={busy}>
              Cancel
            </button>
          </div>
        </form>
      )}
      {problem && (
        <p role="alert" className="notice error">
          {problem}
        </p>
      )}

      <DecisionHistory factId={fact.id} latestId={fact.latest_decision?.id ?? null} />
    </div>
  )
}

function describeDecision(decision: Decision): string {
  const who = `${decision.reviewer}, ${formatTimestamp(decision.decided_at)}`
  const what =
    decision.action === 'correct' && decision.corrected_value
      ? `Corrected to ${money(decision.corrected_value)}`
      : 'Accepted the extracted value'
  return `${what} (${who})${decision.reason ? `: ${decision.reason}` : ''}`
}

function StoredDecision({ decision }: { decision: Decision }) {
  return (
    <p className="stored" data-testid="stored-decision">
      <strong>Stored decision:</strong> {describeDecision(decision)}
    </p>
  )
}

/** Every decision on the fact, oldest first, fetched again whenever a new one is stored. */
function DecisionHistory({ factId, latestId }: { factId: string; latestId: string | null }) {
  if (latestId === null) return null
  return <HistoryList factId={factId} latestId={latestId} />
}

function HistoryList({ factId, latestId }: { factId: string; latestId: string }) {
  const history = useLoad(() => api.listDecisions(factId), `${factId}/${latestId}`)
  return (
    <details className="history">
      <summary>Decision history{history.status === 'ready' && ` (${history.data.length})`}</summary>
      {history.status === 'loading' && <p>Loading…</p>}
      {history.status === 'error' && <p className="notice error">{history.message}</p>}
      {history.status === 'ready' && (
        <ol>
          {history.data.map((d) => (
            <li key={d.id}>{describeDecision(d)}</li>
          ))}
        </ol>
      )}
    </details>
  )
}
