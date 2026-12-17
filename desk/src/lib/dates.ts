// Dates in the contract are ISO 8601. A date such as "2026-09-30" is shown by
// splitting the string, not through Date, so no time zone can move it a day.
const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']

/** "2026-09-30" -> "30 Sep 2026". Anything unexpected is shown as received. */
export function formatDate(isoDate: string): string {
  const match = /^(\d{4})-(\d{2})-(\d{2})$/.exec(isoDate)
  const month = match ? MONTHS[Number(match[2]) - 1] : undefined
  if (!match || !month) return isoDate
  return `${Number(match[3])} ${month} ${match[1]}`
}

/** A timestamp with offset, shown in the reviewer's own time zone. */
export function formatTimestamp(isoTimestamp: string): string {
  const date = new Date(isoTimestamp)
  if (Number.isNaN(date.getTime())) return isoTimestamp
  return date.toLocaleString('en-GB', { dateStyle: 'medium', timeStyle: 'short' })
}
