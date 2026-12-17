import type { Flag } from '../api/types'
import { SEVERITY_TEXT } from '../lib/describe'
import { FLAG_LABELS, METRIC_LABELS } from '../lib/labels'
import { CitationRef } from './CitationRef'
import { ConflictDetail } from './ConflictDetail'

/** Flags in the service's own plain-English words, each with its sources. */
export function FlagList({ flags }: { flags: Flag[] }) {
  return (
    <ul className="flags">
      {flags.map((flag, i) => (
        <li key={i} className={`flag ${flag.severity}`} data-flag-code={flag.code}>
          <div>
            <strong>{FLAG_LABELS[flag.code]}</strong>
            {flag.metric && <> · {METRIC_LABELS[flag.metric]}</>}{' '}
            <span className="severity">{SEVERITY_TEXT[flag.severity]}</span>
          </div>
          <p>{flag.message}</p>
          {flag.code === 'cross_document_conflict' && <ConflictDetail flag={flag} />}
          {flag.citations.length > 0 && (
            <ul className="sources">
              {flag.citations.map((c, j) => (
                <li key={j}>
                  <CitationRef citation={c} />
                </li>
              ))}
            </ul>
          )}
        </li>
      ))}
    </ul>
  )
}
