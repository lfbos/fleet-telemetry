import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import type { Anomaly } from '@/features/anomalies/types'
import type { Vehicle } from '@/features/fleet/types'

import { VehicleCard } from './VehicleCard'

function makeVehicle(overrides: Partial<Vehicle> = {}): Vehicle {
  return {
    vehicle_id: 'v-1',
    current_status: 'idle',
    last_seen_at: new Date(Date.now() - 30_000).toISOString(),
    last_lat: 37.41,
    last_lon: -122.08,
    last_battery_pct: 78,
    ...overrides,
  }
}

function makeAnomaly(overrides: Partial<Anomaly> = {}): Anomaly {
  return {
    id: 1,
    vehicle_id: 'v-1',
    type: 'low_battery',
    severity: 'warning',
    detected_at: new Date().toISOString(),
    details: {},
    source_event_id: null,
    ...overrides,
  }
}

describe('VehicleCard', () => {
  it('renders the vehicle id', () => {
    render(<VehicleCard vehicle={makeVehicle()} latestAnomaly={undefined} />)
    expect(screen.getByText('v-1')).toBeInTheDocument()
  })

  it('renders status text', () => {
    render(
      <VehicleCard
        vehicle={makeVehicle({ current_status: 'moving' })}
        latestAnomaly={undefined}
      />,
    )
    expect(screen.getByText('moving')).toBeInTheDocument()
  })

  it('shows "—" relative time when last_seen_at is null', () => {
    render(
      <VehicleCard
        vehicle={makeVehicle({ last_seen_at: null })}
        latestAnomaly={undefined}
      />,
    )
    expect(screen.getByText('—')).toBeInTheDocument()
  })

  it('renders an anomaly chip when one is provided', () => {
    render(
      <VehicleCard
        vehicle={makeVehicle()}
        latestAnomaly={makeAnomaly({ type: 'low_battery' })}
      />,
    )
    expect(screen.getByText('low battery')).toBeInTheDocument()
  })

  it('does not render an anomaly chip when none is provided', () => {
    render(<VehicleCard vehicle={makeVehicle()} latestAnomaly={undefined} />)
    expect(screen.queryByText(/low battery|overspeed|stuck/i)).toBeNull()
  })

  it('applies fault styling for faulted vehicles', () => {
    const { container } = render(
      <VehicleCard
        vehicle={makeVehicle({ current_status: 'fault' })}
        latestAnomaly={undefined}
      />,
    )
    const card = container.firstChild as HTMLElement
    expect(card.className).toContain('border-rose-300')
  })
})
