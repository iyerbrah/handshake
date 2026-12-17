// The same Api as client.ts, answered in memory from src/fixtures, so the desk
// can be built and shown before the service runs. Decisions are appended and
// current_value / review_status are derived from the latest one, as the
// contract says. Flags are NOT recomputed: working out conflicts and checks is
// the service's job, and copying that logic here would be a second, drifting
// copy. So in fixture mode a correction does not clear a conflict.
import { ApiError, type Api } from './api'
import type { Decision, DocumentDetail } from './types'
import { DECIMAL_STRING } from '../lib/amount'
import { FIXTURE_DOCUMENTS, FIXTURE_SHEETS } from '../fixtures'

const notFound = (what: string) => new ApiError(404, { code: 'not_found', message: `No ${what} with that id.` })
const invalid = (message: string) => new ApiError(422, { code: 'invalid_request', message })

export function createFixtureApi(): Api {
  const documents = new Map<string, DocumentDetail>(
    FIXTURE_DOCUMENTS.map((detail) => [detail.document.id, structuredClone(detail)]),
  )
  const decisions = new Map<string, Decision[]>()
  let decisionCount = 0

  function findFact(factId: string) {
    for (const detail of documents.values()) {
      const fact = detail.facts.find((f) => f.id === factId)
      if (fact) return { detail, fact }
    }
    return null
  }

  return {
    async listDocuments() {
      return [...documents.values()].map((detail) => structuredClone(detail.document))
    },

    async getDocument(documentId) {
      const detail = documents.get(documentId)
      if (!detail) throw notFound('document')
      return structuredClone(detail)
    },

    async uploadDocument(file) {
      const detail = [...documents.values()].find((d) => d.document.filename === file.name)
      if (!detail) {
        throw invalid('Fixture mode only knows the two sample files. Start the service to upload anything else.')
      }
      return { detail: structuredClone(detail), alreadyUploaded: true }
    },

    async getSheet(documentId, sheet) {
      const grid = FIXTURE_SHEETS[documentId]?.[sheet]
      if (!grid) throw notFound('sheet')
      return structuredClone(grid)
    },

    async listDecisions(factId) {
      if (!findFact(factId)) throw notFound('fact')
      return structuredClone(decisions.get(factId) ?? [])
    },

    async createDecision(factId, body) {
      const found = findFact(factId)
      if (!found) throw notFound('fact')
      const { detail, fact } = found
      if (body.reviewer.length === 0) throw invalid('A reviewer name is required.')

      let correctedValue = null
      if (body.action === 'correct') {
        if (!DECIMAL_STRING.test(body.corrected_amount)) throw invalid('The corrected amount is not a plain amount.')
        if (body.reason.length === 0) throw invalid('A correction needs a reason.')
        correctedValue = { amount: body.corrected_amount, unit: fact.extracted_value.unit }
      }

      const decision: Decision = {
        id: `fixture-decision-${++decisionCount}`,
        fact_id: factId,
        action: body.action,
        corrected_value: correctedValue,
        reason: body.reason ?? null,
        reviewer: body.reviewer,
        decided_at: new Date().toISOString(),
      }
      decisions.set(factId, [...(decisions.get(factId) ?? []), decision])

      fact.latest_decision = decision
      fact.review_status = body.action === 'accept' ? 'accepted' : 'corrected'
      fact.current_value = correctedValue ?? { ...fact.extracted_value }
      detail.document.reviewed_count = detail.facts.filter((f) => f.review_status !== 'unreviewed').length
      return structuredClone(fact)
    },

    pageImageUrl() {
      return null
    },
  }
}
