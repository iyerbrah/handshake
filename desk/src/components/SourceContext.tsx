// Lets any citation, however deep in a card, open the source panel of the
// review page it sits on, without passing a callback through every component.
import { createContext, useContext } from 'react'
import type { Citation } from '../api/types'

export interface ReviewContextValue {
  /** The document being reviewed (a citation may point into another one). */
  documentId: string
  openSource: (citation: Citation) => void
}

export const ReviewContext = createContext<ReviewContextValue>({ documentId: '', openSource: () => {} })

export const useReview = () => useContext(ReviewContext)
