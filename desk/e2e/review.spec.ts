// The whole job through the desk, against the real service: upload both
// sample documents, find the NAV conflict, check the source, correct the
// figure, and read back what the service stored.
import { join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { expect, test, type Page } from '@playwright/test'
import { inkAroundHighlight } from './ink'

const SAMPLES = fileURLToPath(new URL('../../samples/', import.meta.url))
const PDF = 'Capital_Account_Statement_Q3_2026.pdf'
const XLSX = 'Investor_Report_Q3_2026.xlsx'
const A4_WIDTH_POINTS = 595.2756

async function upload(page: Page, filename: string) {
  await page.getByLabel(/Statement file/).setInputFiles(join(SAMPLES, filename))
  await page.getByRole('button', { name: 'Upload and extract' }).click()
}

test('upload, review the NAV conflict, check its source, correct it, read it back', async ({ page }, testInfo) => {
  await page.goto('/')
  await expect(page.getByText('No documents yet')).toBeVisible()

  // Upload both documents. The second upload of the same bytes creates nothing.
  await upload(page, PDF)
  await expect(page.getByRole('status')).toContainText(`Extracted 10 figures from ${PDF}`)
  await upload(page, XLSX)
  await expect(page.getByRole('status')).toContainText(`Extracted 7 figures from ${XLSX}`)
  await upload(page, PDF)
  await expect(page.getByRole('status')).toContainText('already uploaded')
  await expect(page.getByRole('row')).toHaveCount(3) // header + two documents

  // The PDF: the page-2 note is flagged, not followed; fund figures are kept apart.
  await page.getByRole('link', { name: PDF }).click()
  const findings = page.getByRole('region', { name: 'Document findings' })
  await expect(findings.locator('[data-flag-code="instruction_like_text"]')).toContainText('not followed')
  await expect(page.getByRole('region', { name: 'Fund-wide figures' }).getByRole('article')).toHaveCount(3)
  const pdfNav = page.getByRole('region', { name: 'Partner figures' }).getByRole('article', { name: 'Ending balance (NAV)' })
  await expect(pdfNav.locator('.amount')).toHaveText('USD 3,410,000')

  // Its source: page 1, with the box on the printed 3,410,000 in the real page image.
  await pdfNav.locator('.source').getByRole('button').click()
  const panel = page.getByRole('complementary', { name: 'Source' })
  await expect(panel.getByRole('heading')).toHaveText(`${PDF} · Page 1`)
  const image = panel.getByRole('img', { name: 'Page 1' })
  await expect.poll(() => image.evaluate((img: HTMLImageElement) => img.complete && img.naturalWidth)).toBeGreaterThan(0)
  const ink = await inkAroundHighlight(panel.getByTestId('pdf-page'), A4_WIDTH_POINTS, 5)
  expect(ink.inside, 'printed digits inside the highlight').toBeGreaterThan(50)
  expect(ink.ring, 'nothing printed just outside the highlight').toBe(0)
  // Control: the same check must fail when the box is moved 60 points left,
  // onto the blank space between the label and the value.
  const highlight = panel.getByTestId('pdf-highlight')
  const left = await highlight.evaluate((el) => el.style.left)
  await highlight.evaluate((el, shift) => (el.style.left = `${parseFloat(el.style.left) - shift}%`), (60 / A4_WIDTH_POINTS) * 100)
  expect((await inkAroundHighlight(panel.getByTestId('pdf-page'), A4_WIDTH_POINTS, 5)).inside).toBe(0)
  await highlight.evaluate((el, value) => (el.style.left = value), left)
  await testInfo.attach('pdf-nav-highlight', { body: await panel.screenshot(), contentType: 'image/png' })
  await panel.screenshot({ path: testInfo.outputPath('pdf-nav-highlight.png') })

  // The XLSX: NAV comes first, with both flags and the PDF's value beside it.
  await page.getByRole('link', { name: '← All documents' }).click()
  await page.getByRole('link', { name: XLSX }).click()
  const partner = page.getByRole('region', { name: 'Partner figures' })
  await expect(partner.getByRole('article').first()).toHaveAttribute('aria-label', 'Ending balance (NAV)')
  const nav = partner.getByRole('article', { name: 'Ending balance (NAV)' })
  await expect(nav.locator('.amount')).toHaveText('USD 3,401,000')
  await expect(nav.locator('[data-flag-code="cross_document_conflict"]')).toBeVisible()
  await expect(nav.locator('[data-flag-code="arithmetic_mismatch"]')).toBeVisible()
  await expect(nav.getByTestId('conflict-other')).toContainText(`${PDF} says USD 3,410,000`)

  // The spreadsheet source: D12 highlighted beside its merged label.
  await nav.locator('.source').getByRole('button').click()
  await expect(panel.locator('td.cited-value')).toHaveText('3401000')
  await expect(panel.locator('td.cited-label')).toHaveText('Closing balance')
  await expect(panel.locator('td.cited-label')).toHaveAttribute('colspan', '3')

  // Correct it.
  await page.getByLabel(/Your name/).fill('E2E Reviewer')
  await nav.getByRole('button', { name: 'Correct' }).click()
  await nav.getByLabel(/Corrected amount/).fill('3,410,000')
  await nav.getByLabel(/Reason/).fill('Movement rows D15:D19 and the PDF both give 3,410,000')
  await nav.getByRole('button', { name: 'Save correction' }).click()

  // What the service stored, after the desk re-fetched it.
  const corrected = async () => {
    await expect(nav.locator('.amount')).toHaveText('USD 3,410,000')
    await expect(nav.locator('.meta')).toContainText('Corrected · extracted value was USD 3,401,000')
    await expect(nav.getByTestId('stored-decision')).toContainText(
      'Corrected to USD 3,410,000 (E2E Reviewer, ',
    )
    await expect(nav.getByTestId('stored-decision')).toContainText('Movement rows D15:D19 and the PDF both give 3,410,000')
    // The flags are worked out again on read: the documents now agree, and the
    // movement rows now add up to the closing balance.
    await expect(nav.locator('[data-flag-code="cross_document_conflict"]')).toHaveCount(0)
    await expect(nav.locator('[data-flag-code="arithmetic_mismatch"]')).toHaveCount(0)
  }
  await corrected()
  await nav.getByText('Decision history (1)').click()
  await expect(nav.locator('.history li')).toHaveCount(1)

  // Still there after a reload: it is stored, not just on screen.
  await page.reload()
  await corrected()
  await expect(page.getByText('None are flagged. 1 reviewed.')).toBeVisible()

  // And the PDF's NAV no longer conflicts either.
  await page.getByRole('link', { name: '← All documents' }).click()
  await page.getByRole('link', { name: PDF }).click()
  await expect(pdfNav.locator('[data-flag-code="cross_document_conflict"]')).toHaveCount(0)
})
