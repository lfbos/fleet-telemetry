import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { relativeTime } from './time'

describe('relativeTime', () => {
  const FIXED_NOW = new Date('2026-05-15T12:00:00Z').getTime()

  beforeEach(() => {
    vi.useFakeTimers()
    vi.setSystemTime(FIXED_NOW)
  })

  afterEach(() => {
    vi.useRealTimers()
  })

  it('returns "—" for null', () => {
    expect(relativeTime(null)).toBe('—')
  })

  it('returns "—" for undefined', () => {
    expect(relativeTime(undefined)).toBe('—')
  })

  it('returns raw input for invalid strings', () => {
    expect(relativeTime('not-a-date')).toBe('not-a-date')
  })

  it.each([
    { delta: 30_000, expected: '30s ago' },
    { delta: 5 * 60_000, expected: '5m ago' },
    { delta: 3 * 60 * 60_000, expected: '3h ago' },
    { delta: 2 * 24 * 60 * 60_000, expected: '2d ago' },
  ])('formats $expected from a delta of $delta ms', ({ delta, expected }) => {
    expect(relativeTime(new Date(FIXED_NOW - delta).toISOString())).toBe(
      expected,
    )
  })
})
