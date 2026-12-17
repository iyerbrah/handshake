// What the desk needs from the service. Two implementations: client.ts (the
// real service over HTTP) and fixtureClient.ts (in memory, for working before
// the service runs). Both use only the generated contract types.
import type {
  Decision,
  DecisionCreate,
  DocumentDetail,
  DocumentSummary,
  Fact,
  Problem,
  SheetGrid,
} from './types'

export interface UploadResult {
  detail: DocumentDetail
  /** True when the same bytes were uploaded before (status 200, nothing new created). */
  alreadyUploaded: boolean
}

export interface Api {
  listDocuments(): Promise<DocumentSummary[]>
  getDocument(documentId: string): Promise<DocumentDetail>
  uploadDocument(file: File): Promise<UploadResult>
  getSheet(documentId: string, sheet: string): Promise<SheetGrid>
  listDecisions(factId: string): Promise<Decision[]>
  createDecision(factId: string, body: DecisionCreate): Promise<Fact>
  /** URL of a rendered PDF page, or null when there is no service to render it (fixture mode). */
  pageImageUrl(documentId: string, page: number): string | null
}

/** A failed call, carrying the contract's Problem body so the desk can show its plain-English message. */
export class ApiError extends Error {
  readonly status: number
  readonly code: string

  constructor(status: number, problem: Problem) {
    super(problem.message)
    this.status = status
    this.code = problem.code
  }
}
