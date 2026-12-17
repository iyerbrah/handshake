import { ApiError } from '../api'

/** Plain-English text for anything a call can throw. */
export function errorMessage(error: unknown): string {
  if (error instanceof ApiError) return error.message
  if (error instanceof TypeError) return 'Could not reach the service. Is it running?'
  return 'Something went wrong. Try again.'
}
