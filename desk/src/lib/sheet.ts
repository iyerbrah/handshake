// Lays out a SheetGrid for display. Cells are placed by their own `ref`
// ("D12"), never by their position in the rows array, so the grid is right
// even if the service leaves out empty cells. Merged ranges ("A12:C12") become
// one cell with colSpan/rowSpan; the cells they cover are not drawn.
import type { SheetGrid } from '../api/types'

export interface CellPosition {
  row: number // 1-based
  col: number // 1-based: A = 1
}

/** "D12" -> { col: 4, row: 12 }, or null if it is not a cell reference. */
export function parseRef(ref: string): CellPosition | null {
  const match = /^([A-Z]+)(\d+)$/.exec(ref)
  if (!match?.[1] || !match[2]) return null
  let col = 0
  for (const letter of match[1]) col = col * 26 + (letter.charCodeAt(0) - 64)
  return { col, row: Number(match[2]) }
}

/** 1 -> "A", 27 -> "AA". */
export function columnName(col: number): string {
  let name = ''
  for (let n = col; n > 0; n = Math.floor((n - 1) / 26)) name = String.fromCharCode(65 + ((n - 1) % 26)) + name
  return name
}

export interface LaidOutCell {
  ref: string
  value: string | null
  colSpan: number
  rowSpan: number
}

export interface SheetLayout {
  columns: string[] // "A", "B", ...
  rows: { number: number; cells: LaidOutCell[] }[]
}

export function layoutSheet(grid: SheetGrid): SheetLayout {
  const values = new Map<string, string | null>()
  let maxRow = 0
  let maxCol = 0
  for (const cell of grid.rows.flat()) {
    const pos = parseRef(cell.ref)
    if (!pos) continue
    values.set(cell.ref, cell.value)
    maxRow = Math.max(maxRow, pos.row)
    maxCol = Math.max(maxCol, pos.col)
  }

  const spans = new Map<string, { colSpan: number; rowSpan: number }>()
  const covered = new Set<string>()
  for (const range of grid.merged_ranges) {
    const [from, to] = range.split(':').map(parseRef)
    if (!from || !to) continue
    spans.set(`${columnName(from.col)}${from.row}`, {
      colSpan: to.col - from.col + 1,
      rowSpan: to.row - from.row + 1,
    })
    for (let r = from.row; r <= to.row; r++) {
      for (let c = from.col; c <= to.col; c++) {
        if (r !== from.row || c !== from.col) covered.add(`${columnName(c)}${r}`)
      }
    }
    maxRow = Math.max(maxRow, to.row)
    maxCol = Math.max(maxCol, to.col)
  }

  const columns = Array.from({ length: maxCol }, (_, i) => columnName(i + 1))
  const rows = Array.from({ length: maxRow }, (_, i) => {
    const number = i + 1
    const cells: LaidOutCell[] = []
    for (const column of columns) {
      const ref = `${column}${number}`
      if (covered.has(ref)) continue
      const span = spans.get(ref) ?? { colSpan: 1, rowSpan: 1 }
      cells.push({ ref, value: values.get(ref) ?? null, ...span })
    }
    return { number, cells }
  })
  return { columns, rows }
}

/** The top-left cell of the merged range that contains `ref`, or `ref` itself. */
export function anchorOf(ref: string, mergedRanges: string[]): string {
  const pos = parseRef(ref)
  if (!pos) return ref
  for (const range of mergedRanges) {
    const [from, to] = range.split(':').map(parseRef)
    if (from && to && pos.row >= from.row && pos.row <= to.row && pos.col >= from.col && pos.col <= to.col) {
      return `${columnName(from.col)}${from.row}`
    }
  }
  return ref
}
