import type { Anomaly } from '@/features/anomalies/types'
import type { Vehicle } from '@/features/fleet/types'

import type { VehicleFilter } from './VehicleFilterBar'

export function applyFilters(
  vehicles: Vehicle[],
  latestByVehicle: Map<string, Anomaly>,
  filter: VehicleFilter,
  search: string,
): Vehicle[] {
  const needle = search.trim().toLowerCase()
  return vehicles.filter((v) => {
    const hasTelemetry = v.last_seen_at !== null

    if (filter === 'active' && !hasTelemetry) return false
    if (filter === 'inactive' && hasTelemetry) return false
    if (filter === 'anomaly') {
      if (!hasTelemetry) return false
      if (!latestByVehicle.has(v.vehicle_id)) return false
    }
    if (
      filter === 'fault' ||
      filter === 'moving' ||
      filter === 'charging' ||
      filter === 'idle'
    ) {
      if (!hasTelemetry) return false
      if (v.current_status !== filter) return false
    }
    // 'all' applies no telemetry or status gate.

    if (needle !== '' && !v.vehicle_id.toLowerCase().includes(needle)) {
      return false
    }
    return true
  })
}
