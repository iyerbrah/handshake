// What every card on a review page needs from the page, without passing it
// through every component: which document this is, how to open a source, who
// is reviewing, and how to re-fetch after a decision.
import { createContext, useContext } from 'react'
import type { Citation } from '../api/types'

export interface ReviewContextValue {
  /** The document being reviewed (a citation may point into another one). */
  documentId: string
  openSource: (citation: Citation) => void
  reviewer: string
  /** Re-fetch the document from the service, so the page shows what is stored. */
  refresh: () => void
}

export const ReviewContext = createContext<ReviewContextValue>({
  documentId: '',
  openSource: () => {},
  reviewer: '',
  refresh: () => {},
})

export const useReview = () => useContext(ReviewContext)
