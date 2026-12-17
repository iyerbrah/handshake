import { useEffect, useRef } from 'react'
import { api } from '../api'
import type { Citation, PdfCitation, XlsxCitation } from '../api/types'
import { citationPlace } from '../lib/describe'
import { highlightBox } from '../lib/pdfBox'
import { anchorOf, layoutSheet } from '../lib/sheet'
import { useLoad } from '../lib/useLoad'

/** The cited document, opened at the cited spot with the value highlighted. */
export function SourcePanel({ citation, onClose }: { citation: Citation; onClose: () => void }) {
  // Always the citation's own document: a conflict on the XLSX cites the PDF.
  const detail = useLoad(() => api.getDocument(citation.document_id), citation.document_id)
  const filename = detail.status === 'ready' ? detail.data.document.filename : 'Loading…'

  return (
    <aside className="source-panel panel" aria-label="Source">
      <div className="source-head">
        <h2>
          {filename} · {citationPlace(citation)}
        </h2>
        <button type="button" onClick={onClose}>
          Close
        </button>
      </div>
      {detail.status === 'error' && (
        <p role="alert" className="notice error">
          {detail.message}
        </p>
      )}
      {citation.kind === 'pdf' ? <PdfSource citation={citation} /> : <XlsxSource citation={citation} />}
    </aside>
  )
}

function PdfSource({ citation }: { citation: PdfCitation }) {
  const url = api.pageImageUrl(citation.document_id, citation.page)
  const box = highlightBox(citation)
  const boxStyle = { left: `${box.left}%`, top: `${box.top}%`, width: `${box.width}%`, height: `${box.height}%` }
  return (
    <>
      <p className="meta">
        Line as printed: <q>{citation.line_text}</q>
      </p>
      <div
        className="pdf-page"
        style={{ aspectRatio: `${citation.page_width} / ${citation.page_height}` }}
        data-testid="pdf-page"
      >
        {url ? (
          <img src={url} alt={`Page ${citation.page}`} />
        ) : (
          <p className="no-image">No page image in fixture mode. The box shows where the value sits on the page.</p>
        )}
        <div className="pdf-highlight" style={boxStyle} data-testid="pdf-highlight" />
      </div>
    </>
  )
}

function XlsxSource({ citation }: { citation: XlsxCitation }) {
  const grid = useLoad(
    () => api.getSheet(citation.document_id, citation.sheet),
    `${citation.document_id}/${citation.sheet}`,
  )
  const scroller = useRef<HTMLDivElement>(null)
  const valueCell = useRef<HTMLTableCellElement>(null)
  // Bring the cited row into view inside the grid only; the page itself stays put.
  useEffect(() => {
    const box = scroller.current
    const cell = valueCell.current
    if (box && cell) box.scrollTop = cell.offsetTop - box.clientHeight / 2
  }, [grid.status, citation])

  if (grid.status === 'loading') return <p>Loading the sheet…</p>
  if (grid.status === 'error') return <p role="alert" className="notice error">{grid.message}</p>

  const layout = layoutSheet(grid.data)
  const valueRef = anchorOf(citation.cell, grid.data.merged_ranges)
  const labelRef = anchorOf(citation.label_cell, grid.data.merged_ranges)
  return (
    <>
      <p className="meta">
        Sheet <q>{citation.sheet}</q>, value in {citation.cell}, label <q>{citation.label_text}</q> in{' '}
        {citation.label_cell}. Values are shown as stored in the cell.
      </p>
      <div className="sheet-scroll" ref={scroller}>
        <table className="sheet">
          <thead>
            <tr>
              <th />
              {layout.columns.map((c) => (
                <th key={c}>{c}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {layout.rows.map((row) => (
              <tr key={row.number}>
                <th>{row.number}</th>
                {row.cells.map((cell) => {
                  const role = cell.ref === valueRef ? 'cited-value' : cell.ref === labelRef ? 'cited-label' : undefined
                  return (
                    <td
                      key={cell.ref}
                      colSpan={cell.colSpan}
                      rowSpan={cell.rowSpan}
                      className={role}
                      ref={role === 'cited-value' ? valueCell : undefined}
                      data-ref={cell.ref}
                    >
                      {cell.value}
                    </td>
                  )
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  )
}
