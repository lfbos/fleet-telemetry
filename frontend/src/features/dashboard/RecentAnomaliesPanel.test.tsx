import { render, screen } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'

import type { Anomaly } from '@/features/anomalies/types'

import { RecentAnomaliesPanel } from './RecentAnomaliesPanel'

const useGetAnomaliesQuery = vi.fn()

vi.mock('@/features/anomalies/anomaliesApi', () => ({
  useGetAnomaliesQuery: (...args: unknown[]) => useGetAnomaliesQuery(...args),
}))

function anomaly(overrides: Partial<Anomaly> = {}): Anomaly {
  return {
    id: 1,
    vehicle_id: 'v-1',
    type: 'low_battery',
    severity: 'warning',
    detected_at: new Date(Date.now() - 30_000).toISOString(),
    details: {},
    source_event_id: null,
    ...overrides,
  }
}

describe('RecentAnomaliesPanel', () => {
  it('renders an empty state when the list is empty', () => {
    useGetAnomaliesQuery.mockReturnValue({
      data: { anomalies: [] },
      isLoading: false,
      error: undefined,
    })
    render(<RecentAnomaliesPanel />)
    expect(screen.getByText(/no anomalies in view/i)).toBeInTheDocument()
  })

  it('renders a loading state while fetching', () => {
    useGetAnomaliesQuery.mockReturnValue({
      data: undefined,
      isLoading: true,
      error: undefined,
    })
    render(<RecentAnomaliesPanel />)
    expect(screen.getByText(/loading anomalies/i)).toBeInTheDocument()
  })

  it('renders an error message when the request fails', () => {
    useGetAnomaliesQuery.mockReturnValue({
      data: { anomalies: [] },
      isLoading: false,
      error: { status: 500 },
    })
    render(<RecentAnomaliesPanel />)
    expect(screen.getByText(/could not load anomalies/i)).toBeInTheDocument()
  })

  it('renders a row per anomaly with vehicle id, type, and severity', () => {
    useGetAnomaliesQuery.mockReturnValue({
      data: {
        anomalies: [
          anomaly({ id: 1, vehicle_id: 'v-7', type: 'overspeed', severity: 'critical' }),
          anomaly({ id: 2, vehicle_id: 'v-3', type: 'low_battery', severity: 'warning' }),
        ],
      },
      isLoading: false,
      error: undefined,
    })
    render(<RecentAnomaliesPanel />)
    expect(screen.getByText('v-7')).toBeInTheDocument()
    expect(screen.getByText('overspeed')).toBeInTheDocument()
    expect(screen.getByText('v-3')).toBeInTheDocument()
    expect(screen.getByText('low battery')).toBeInTheDocument()
    expect(screen.getByLabelText('critical')).toBeInTheDocument()
    expect(screen.getByLabelText('warning')).toBeInTheDocument()
  })
})
