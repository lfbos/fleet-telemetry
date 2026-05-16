import { describe, expect, it } from 'vitest'

import type { Anomaly } from '@/features/anomalies/types'
import type { Vehicle, VehicleStatus } from '@/features/fleet/types'

import { applyFilters } from './applyFilters'

function v(
  id: string,
  status: VehicleStatus,
  last_seen_at: string | null,
): Vehicle {
  return {
    vehicle_id: id,
    current_status: status,
    last_seen_at,
    last_lat: null,
    last_lon: null,
    last_battery_pct: null,
  }
}

function a(vehicle_id: string): Anomaly {
  return {
    id: 1,
    vehicle_id,
    type: 'low_battery',
    severity: 'warning',
    detected_at: '2026-05-15T00:00:00Z',
    details: {},
    source_event_id: null,
  }
}

const ACTIVE_IDLE = v('v-1', 'idle', '2026-05-15T00:00:00Z')
const ACTIVE_FAULT = v('v-2', 'fault', '2026-05-15T00:00:00Z')
const ACTIVE_MOVING = v('v-3', 'moving', '2026-05-15T00:00:00Z')
const INACTIVE = v('v-9', 'idle', null)

describe('applyFilters', () => {
  it('"active" hides vehicles with no telemetry', () => {
    const result = applyFilters(
      [ACTIVE_IDLE, ACTIVE_FAULT, INACTIVE],
      new Map(),
      'active',
      '',
    )
    expect(result.map((x) => x.vehicle_id)).toEqual(['v-1', 'v-2'])
  })

  it('"inactive" shows only vehicles with no telemetry', () => {
    const result = applyFilters(
      [ACTIVE_IDLE, INACTIVE],
      new Map(),
      'inactive',
      '',
    )
    expect(result.map((x) => x.vehicle_id)).toEqual(['v-9'])
  })

  it('"all" includes vehicles with no telemetry', () => {
    const result = applyFilters(
      [ACTIVE_IDLE, INACTIVE],
      new Map(),
      'all',
      '',
    )
    expect(result.map((x) => x.vehicle_id)).toEqual(['v-1', 'v-9'])
  })

  it('status filters require telemetry', () => {
    const fakeIdleInactive = v('v-fake', 'idle', null)
    const result = applyFilters(
      [ACTIVE_IDLE, fakeIdleInactive],
      new Map(),
      'idle',
      '',
    )
    expect(result.map((x) => x.vehicle_id)).toEqual(['v-1'])
  })

  it('"anomaly" requires telemetry and a recent anomaly', () => {
    const anomalies = new Map([['v-2', a('v-2')]])
    const result = applyFilters(
      [ACTIVE_IDLE, ACTIVE_FAULT, ACTIVE_MOVING],
      anomalies,
      'anomaly',
      '',
    )
    expect(result.map((x) => x.vehicle_id)).toEqual(['v-2'])
  })

  it('search narrows by case-insensitive substring on vehicle_id', () => {
    const result = applyFilters(
      [v('vehicle-a1', 'idle', '2026-05-15T00:00:00Z'), v('vehicle-b2', 'idle', '2026-05-15T00:00:00Z')],
      new Map(),
      'all',
      'A1',
    )
    expect(result.map((x) => x.vehicle_id)).toEqual(['vehicle-a1'])
  })
})
