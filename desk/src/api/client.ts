// The real service, reached through the Vite proxy at /api. Every call goes
// through openapi-fetch typed by the generated `paths`, so a path, method,
// parameter or response that drifts from the contract fails to compile.
import createClient from 'openapi-fetch'
import type { paths } from './contract'
import { ApiError, type Api } from './api'
import type { Problem } from './types'

export const http = createClient<paths>({ baseUrl: '/api' })

interface Result<T> {
  data?: T
  error?: unknown
  response: Response
}

function isProblem(body: unknown): body is Problem {
  return (
    typeof body === 'object' &&
    body !== null &&
    typeof (body as Problem).code === 'string' &&
    typeof (body as Problem).message === 'string'
  )
}

/** Returns the body of a 2xx response, or throws an ApiError carrying the Problem. */
function unwrap<T>({ data, error, response }: Result<T>): T {
  if (response.ok && data !== undefined) return data
  const problem: Problem = isProblem(error)
    ? error
    : {
        code: 'internal_error',
        message: `The service did not give a usable answer (HTTP ${response.status}). Is the extraction service running?`,
      }
  throw new ApiError(response.status, problem)
}

export const httpApi: Api = {
  async listDocuments() {
    return unwrap(await http.GET('/documents'))
  },

  async getDocument(documentId) {
    return unwrap(await http.GET('/documents/{document_id}', { params: { path: { document_id: documentId } } }))
  },

  async uploadDocument(file) {
    const result = await http.POST('/documents', {
      // The generated type says `string` for `format: binary`; the real value is
      // the File, which the serializer below puts into multipart form data.
      body: { file: file as unknown as string },
      bodySerializer: () => {
        const form = new FormData()
        form.append('file', file)
        return form
      },
    })
    return { detail: unwrap(result), alreadyUploaded: result.response.status === 200 }
  },

  async getSheet(documentId, sheet) {
    return unwrap(
      await http.GET('/documents/{document_id}/sheets/{sheet}', {
        params: { path: { document_id: documentId, sheet } },
      }),
    )
  },

  async listDecisions(factId) {
    return unwrap(await http.GET('/facts/{fact_id}/decisions', { params: { path: { fact_id: factId } } }))
  },

  async createDecision(factId, body) {
    return unwrap(await http.POST('/facts/{fact_id}/decisions', { params: { path: { fact_id: factId } }, body }))
  },

  pageImageUrl(documentId, page) {
    return `/api/documents/${encodeURIComponent(documentId)}/pages/${page}/image`
  },
}
