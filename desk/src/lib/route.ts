// Two pages, addressed by the URL hash so a review can be linked and reloaded
// without a router library or any server setup.
//   #/                     the document list
//   #/documents/<id>       one document's review
import { useEffect, useState } from 'react'

export type Route = { page: 'list' } | { page: 'document'; documentId: string }

export function parseRoute(hash: string): Route {
  const match = /^#\/documents\/([^/]+)$/.exec(hash)
  if (match?.[1]) return { page: 'document', documentId: decodeURIComponent(match[1]) }
  return { page: 'list' }
}

export function documentHref(documentId: string): string {
  return `#/documents/${encodeURIComponent(documentId)}`
}

export const LIST_HREF = '#/'

export function useRoute(): Route {
  const [route, setRoute] = useState(() => parseRoute(window.location.hash))
  useEffect(() => {
    const onChange = () => setRoute(parseRoute(window.location.hash))
    window.addEventListener('hashchange', onChange)
    return () => window.removeEventListener('hashchange', onChange)
  }, [])
  return route
}
