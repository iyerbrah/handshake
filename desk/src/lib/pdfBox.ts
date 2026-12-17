// Where to draw a citation's box on the rendered page. The bbox is in PDF
// points from the top-left; the contract says to scale it by
// image width / page_width. Expressing it as percentages of the page does that
// scaling for any rendered size, with no need to measure the image.
import type { PdfCitation } from '../api/types'

export interface BoxPercent {
  left: number
  top: number
  width: number
  height: number
}

/** A little room around the value so the outline does not sit on the digits. */
const PAD_POINTS = 3

export function highlightBox(citation: Pick<PdfCitation, 'bbox' | 'page_width' | 'page_height'>): BoxPercent {
  const { bbox, page_width: w, page_height: h } = citation
  const x0 = Math.max(0, bbox.x0 - PAD_POINTS)
  const top = Math.max(0, bbox.top - PAD_POINTS)
  const x1 = Math.min(w, bbox.x1 + PAD_POINTS)
  const bottom = Math.min(h, bbox.bottom + PAD_POINTS)
  return {
    left: (x0 / w) * 100,
    top: (top / h) * 100,
    width: ((x1 - x0) / w) * 100,
    height: ((bottom - top) / h) * 100,
  }
}
