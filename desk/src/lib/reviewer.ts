// The reviewer's name, remembered in this browser. There is no sign-in, so the
// contract takes the name as free text on each decision.
import { useState } from 'react'

const KEY = 'handshake.reviewer'

function read(): string {
  try {
    return window.localStorage.getItem(KEY) ?? ''
  } catch {
    return ''
  }
}

export function useReviewer(): [string, (name: string) => void] {
  const [name, setName] = useState(read)
  const update = (next: string) => {
    setName(next)
    try {
      window.localStorage.setItem(KEY, next)
    } catch {
      // Private browsing can refuse storage; the name still works for this visit.
    }
  }
  return [name, update]
}
