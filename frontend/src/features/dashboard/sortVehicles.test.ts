import { describe, expect, it } from 'vitest'

import type { Anomaly } from '@/features/anomalies/types'
import type { Vehicle, VehicleStatus } from '@/features/fleet/types'

import { sortByPriority } from './sortVehicles'

function v(id: string, status: VehicleStatus): Vehicle {
  return {
    vehicle_id: id,
    current_status: status,
    last_seen_at: null,
    last_lat: null,
    last_lon: null,
    last_battery_pct: null,
  }
}

function a(
  vehicle_id: string,
  severity: Anomaly['severity'],
): Anomaly {
  return {
    id: 1,
    vehicle_id,
    type: 'low_battery',
    severity,
    detected_at: '2026-05-15T00:00:00Z',
    details: {},
    source_event_id: null,
  }
}

describe('sortByPriority', () => {
  it('puts faulted vehicles first; idle vehicles last', () => {
    const vehicles = [v('v-1', 'idle'), v('v-2', 'fault'), v('v-3', 'moving')]
    const sorted = sortByPriority(vehicles, new Map())
    expect(sorted.map((x) => x.vehicle_id)).toEqual(['v-2', 'v-3', 'v-1'])
  })

  it('orders by severity then by status', () => {
    const vehicles = [
      v('v-idle', 'idle'),
      v('v-mov', 'moving'),
      v('v-warn', 'idle'),
      v('v-crit', 'idle'),
      v('v-fault', 'fault'),
      v('v-charge', 'charging'),
    ]
    const anomalies = new Map<string, Anomaly>([
      ['v-warn', a('v-warn', 'warning')],
      ['v-crit', a('v-crit', 'critical')],
    ])
    const sorted = sortByPriority(vehicles, anomalies)
    expect(sorted.map((x) => x.vehicle_id)).toEqual([
      'v-fault',
      'v-crit',
      'v-warn',
      'v-mov',
      'v-charge',
      'v-idle',
    ])
  })

  it('breaks ties with a natural compare on the trailing number', () => {
    const vehicles = [
      v('v-10', 'idle'),
      v('v-2', 'idle'),
      v('v-1', 'idle'),
      v('v-20', 'idle'),
    ]
    const sorted = sortByPriority(vehicles, new Map())
    expect(sorted.map((x) => x.vehicle_id)).toEqual([
      'v-1',
      'v-2',
      'v-10',
      'v-20',
    ])
  })

  it('does not mutate the input array', () => {
    const vehicles = [v('v-2', 'idle'), v('v-1', 'fault')]
    const original = [...vehicles]
    sortByPriority(vehicles, new Map())
    expect(vehicles).toEqual(original)
  })
})
