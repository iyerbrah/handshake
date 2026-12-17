import { describe, expect, it } from 'vitest'
import { documentHref, parseRoute } from './route'

describe('parseRoute', () => {
  it('reads the list and document pages', () => {
    expect(parseRoute('')).toEqual({ page: 'list' })
    expect(parseRoute('#/')).toEqual({ page: 'list' })
    expect(parseRoute('#/documents/abc-123')).toEqual({ page: 'document', documentId: 'abc-123' })
  })

  it('falls back to the list for anything else', () => {
    expect(parseRoute('#/documents/')).toEqual({ page: 'list' })
    expect(parseRoute('#/documents/a/b')).toEqual({ page: 'list' })
    expect(parseRoute('#/nowhere')).toEqual({ page: 'list' })
  })

  it('round-trips ids that need escaping', () => {
    const id = 'doc 1/2?x'
    expect(parseRoute(documentHref(id))).toEqual({ page: 'document', documentId: id })
  })
})
