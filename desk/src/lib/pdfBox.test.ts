import { describe, expect, it } from 'vitest'
import { highlightBox } from './pdfBox'

describe('highlightBox', () => {
  it('scales PDF points to the rendered page, with a small margin', () => {
    const box = highlightBox({ bbox: { x0: 103, top: 203, x1: 197, bottom: 297 }, page_width: 1000, page_height: 500 })
    expect(box.left).toBeCloseTo(10)
    expect(box.top).toBeCloseTo(40)
    expect(box.width).toBeCloseTo(10)
    expect(box.height).toBeCloseTo(20)
  })

  it('matches pixel scaling by image width / page_width at any size', () => {
    // A 1190 px wide render of an A4 page (595.2756 pt): 2 px per point.
    const citation = { bbox: { x0: 492.16, top: 482.07, x1: 536.64, bottom: 492.07 }, page_width: 595.2756, page_height: 841.8898 }
    const box = highlightBox(citation)
    const imageWidth = 1190.5512
    const scale = imageWidth / citation.page_width
    expect((box.left / 100) * imageWidth).toBeCloseTo((492.16 - 3) * scale, 6)
  })

  it('stays on the page at the edges', () => {
    const box = highlightBox({ bbox: { x0: 0, top: 0, x1: 100, bottom: 100 }, page_width: 100, page_height: 100 })
    expect(box).toEqual({ left: 0, top: 0, width: 100, height: 100 })
  })
})
