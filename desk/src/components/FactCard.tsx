import type { Fact, Value } from '../api/types'
import { formatAmount } from '../lib/amount'
import { CONFIDENCE_TEXT, periodText, scaleText } from '../lib/describe'
import { factLabel } from '../lib/labels'
import { worstSeverity } from '../lib/sort'
import { CitationRef } from './CitationRef'
import { DecisionPanel } from './DecisionPanel'
import { FlagList } from './FlagList'

export function money(value: Value): string {
  return `${value.unit} ${formatAmount(value.amount)}`
}

const STATUS_TEXT: Record<Fact['review_status'], string> = {
  unreviewed: 'Not reviewed',
  accepted: 'Accepted',
  corrected: 'Corrected',
}

export function FactCard({ fact }: { fact: Fact }) {
  const label = factLabel(fact)
  const scale = scaleText(fact.scale)
  const changed = fact.current_value.amount !== fact.extracted_value.amount
  return (
    <article className={`fact ${worstSeverity(fact) ?? 'clear'}`} aria-label={label} data-fact-id={fact.id}>
      <header className="fact-head">
        <h3>{label}</h3>
        <span className="amount">{money(fact.current_value)}</span>
      </header>

      <p className="meta">
        {periodText(fact)} · printed as <code>{fact.as_printed}</code>
        {scale && <> ({scale})</>} · <span className={`status ${fact.review_status}`}>{STATUS_TEXT[fact.review_status]}</span>
        {changed && <> · extracted value was {money(fact.extracted_value)}</>}
        {fact.method === 'llm' && <> · proposed by the AI fallback</>}
      </p>

      {fact.flags.length > 0 && <FlagList flags={fact.flags} />}

      <p className="source">
        Source: <CitationRef citation={fact.citation} />
      </p>

      <details className="confidence">
        <summary>
          {CONFIDENCE_TEXT[fact.confidence.level]}: why ({fact.confidence.reasons.length})
        </summary>
        <ul>
          {fact.confidence.reasons.map((reason, i) => (
            <li key={i}>
              {reason.text}
              {reason.citations.length > 0 && (
                <ul className="sources">
                  {reason.citations.map((c, j) => (
                    <li key={j}>
                      <CitationRef citation={c} />
                    </li>
                  ))}
                </ul>
              )}
            </li>
          ))}
        </ul>
      </details>

      <DecisionPanel fact={fact} />
    </article>
  )
}
