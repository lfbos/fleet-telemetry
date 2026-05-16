import { describe, expect, it } from 'vitest'

import { latestAnomalyByVehicle } from './anomaliesApi'
import type { Anomaly } from './types'

function makeAnomaly(
  id: number,
  vehicle_id: string,
  detected_at: string,
  overrides: Partial<Anomaly> = {},
): Anomaly {
  return {
    id,
    vehicle_id,
    type: 'low_battery',
    severity: 'warning',
    detected_at,
    details: {},
    source_event_id: null,
    ...overrides,
  }
}

describe('latestAnomalyByVehicle', () => {
  it('returns an empty map for an empty list', () => {
    expect(latestAnomalyByVehicle([])).toEqual(new Map())
  })

  it('keeps only the first occurrence per vehicle', () => {
    // Server returns anomalies sorted desc by detected_at, so the first
    // occurrence per vehicle is the most recent.
    const anomalies: Anomaly[] = [
      makeAnomaly(3, 'v-1', '2026-05-14T12:00:00Z'),
      makeAnomaly(2, 'v-2', '2026-05-14T11:00:00Z'),
      makeAnomaly(1, 'v-1', '2026-05-14T10:00:00Z'),
    ]
    const result = latestAnomalyByVehicle(anomalies)
    expect(result.size).toBe(2)
    expect(result.get('v-1')?.id).toBe(3)
    expect(result.get('v-2')?.id).toBe(2)
  })

  it('returns vehicles with no anomalies as undefined via Map.get', () => {
    const result = latestAnomalyByVehicle([
      makeAnomaly(1, 'v-1', '2026-05-14T10:00:00Z'),
    ])
    expect(result.get('v-99')).toBeUndefined()
  })
})
