/**
 * Returns a human-readable relative time string (e.g. "3 minutes ago")
 * for a given ISO 8601 timestamp. Falls back to the raw string on parse
 * error.
 */
export function relativeTime(isoString: string | null | undefined): string {
  if (isoString === null || isoString === undefined) return '—'

  const date = new Date(isoString)
  if (isNaN(date.getTime())) return isoString

  const diffMs = Date.now() - date.getTime()
  const diffSec = Math.floor(diffMs / 1000)

  if (diffSec < 60) return `${diffSec}s ago`
  const diffMin = Math.floor(diffSec / 60)
  if (diffMin < 60) return `${diffMin}m ago`
  const diffHr = Math.floor(diffMin / 60)
  if (diffHr < 24) return `${diffHr}h ago`
  const diffDay = Math.floor(diffHr / 24)
  return `${diffDay}d ago`
}
