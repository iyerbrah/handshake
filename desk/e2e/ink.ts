// Checks, in the real rendered page image, that the highlight box sits on
// printed text: there is ink inside the box, and no ink in a thin ring just
// outside it (so the value is not cut off and the box is not on a blank area
// or on the line above or below).
import type { Locator } from '@playwright/test'

export interface InkReport {
  inside: number // dark pixels inside the box
  ring: number // dark pixels in the ring just outside it
  boxPx: { x0: number; y0: number; x1: number; y1: number }
}

/**
 * `pagePanel` is the .pdf-page element: the image fills it and the highlight is
 * positioned in percent of it. `ringPoints` is the ring width in PDF points.
 */
export async function inkAroundHighlight(pagePanel: Locator, pageWidthPoints: number, ringPoints: number): Promise<InkReport> {
  return pagePanel.evaluate(
    (panel, [pageWidth, ring]) => {
      const img = panel.querySelector('img') as HTMLImageElement
      const box = panel.querySelector('[data-testid="pdf-highlight"]') as HTMLElement
      const w = img.naturalWidth
      const h = img.naturalHeight
      const canvas = document.createElement('canvas')
      canvas.width = w
      canvas.height = h
      const ctx = canvas.getContext('2d')!
      ctx.drawImage(img, 0, 0)
      const data = ctx.getImageData(0, 0, w, h).data

      // The highlight's position is set in percent of the page, so the same
      // percentages give its place in the image's own pixels.
      const pct = (v: string) => parseFloat(v) / 100
      const x0 = Math.round(pct(box.style.left) * w)
      const y0 = Math.round(pct(box.style.top) * h)
      const x1 = Math.round((pct(box.style.left) + pct(box.style.width)) * w)
      const y1 = Math.round((pct(box.style.top) + pct(box.style.height)) * h)
      const ringPx = Math.round((ring * w) / pageWidth)

      const dark = (x: number, y: number) => {
        const i = (y * w + x) * 4
        return data[i]! + data[i + 1]! + data[i + 2]! < 3 * 128
      }
      let inside = 0
      let ringCount = 0
      for (let y = Math.max(0, y0 - ringPx); y < Math.min(h, y1 + ringPx); y++) {
        for (let x = Math.max(0, x0 - ringPx); x < Math.min(w, x1 + ringPx); x++) {
          if (!dark(x, y)) continue
          if (x >= x0 && x < x1 && y >= y0 && y < y1) inside++
          else ringCount++
        }
      }
      return { inside, ring: ringCount, boxPx: { x0, y0, x1, y1 } }
    },
    [pageWidthPoints, ringPoints] as const,
  )
}
