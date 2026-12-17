import { describe, expect, it } from 'vitest'
import type { SheetGrid } from '../api/types'
import { INVESTOR_SHEET } from '../fixtures/sheet'
import { anchorOf, columnName, layoutSheet, parseRef } from './sheet'

describe('cell references', () => {
  it('parse and name columns', () => {
    expect(parseRef('D12')).toEqual({ col: 4, row: 12 })
    expect(parseRef('AA3')).toEqual({ col: 27, row: 3 })
    expect(parseRef('d12')).toBeNull()
    expect(columnName(1)).toBe('A')
    expect(columnName(26)).toBe('Z')
    expect(columnName(27)).toBe('AA')
  })
})

describe('layoutSheet', () => {
  const layout = layoutSheet(INVESTOR_SHEET)
  const row = (n: number) => layout.rows[n - 1]!.cells

  it('draws a label merged across A:C as one cell beside its value', () => {
    expect(row(12)).toEqual([
      { ref: 'A12', value: 'Closing balance', colSpan: 3, rowSpan: 1 },
      { ref: 'D12', value: '3401000', colSpan: 1, rowSpan: 1 },
    ])
    expect(row(1)).toEqual([{ ref: 'A1', value: 'NORTHVALE GROWTH FUND III, L.P. : INVESTOR REPORT', colSpan: 4, rowSpan: 1 }])
    expect(layout.columns).toEqual(['A', 'B', 'C', 'D'])
    expect(layout.rows).toHaveLength(21)
  })

  it('places cells by ref, even when the service leaves cells out', () => {
    const sparse: SheetGrid = { sheet: 'S', rows: [[{ ref: 'C3', value: 'x' }]], merged_ranges: [] }
    const out = layoutSheet(sparse)
    expect(out.columns).toEqual(['A', 'B', 'C'])
    expect(out.rows[2]!.cells.map((c) => [c.ref, c.value])).toEqual([
      ['A3', null],
      ['B3', null],
      ['C3', 'x'],
    ])
  })

  it('spans rows too', () => {
    const tall: SheetGrid = { sheet: 'S', rows: [[{ ref: 'A1', value: 'tall' }]], merged_ranges: ['A1:A2'] }
    const out = layoutSheet(tall)
    expect(out.rows[0]!.cells[0]).toMatchObject({ rowSpan: 2 })
    expect(out.rows[1]!.cells).toEqual([])
  })
})

describe('anchorOf', () => {
  it('finds the visible cell for a ref inside a merged range', () => {
    expect(anchorOf('B12', INVESTOR_SHEET.merged_ranges)).toBe('A12')
    expect(anchorOf('D12', INVESTOR_SHEET.merged_ranges)).toBe('D12')
  })
})
