import { useEffect, useState } from 'react'
import { errorMessage } from './errors'

export type Load<T> = { status: 'loading' } | { status: 'error'; message: string } | { status: 'ready'; data: T }

/**
 * Runs `load` when the component mounts and whenever `key` changes (pass a new
 * key to re-fetch). A result that arrives after the key has moved on is dropped.
 */
export function useLoad<T>(load: () => Promise<T>, key: string): Load<T> {
  const [state, setState] = useState<Load<T>>({ status: 'loading' })
  useEffect(() => {
    let current = true
    load().then(
      (data) => current && setState({ status: 'ready', data }),
      (error: unknown) => current && setState({ status: 'error', message: errorMessage(error) }),
    )
    return () => {
      current = false
    }
    // `load` is a new function on every render; `key` says when to run it again.
  }, [key])
  return state
}
