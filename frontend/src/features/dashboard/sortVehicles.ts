import type { Anomaly } from '@/features/anomalies/types'
import type { Vehicle } from '@/features/fleet/types'

/**
 * Lower number sorts first. Faulted vehicles always come first so the
 * operator sees them at the top; then vehicles with anomalies (critical
 * before warning); then normal statuses.
 */
function priority(vehicle: Vehicle, latestAnomaly: Anomaly | undefined): number {
  if (vehicle.current_status === 'fault') return 0
  if (latestAnomaly?.severity === 'critical') return 1
  if (latestAnomaly?.severity === 'warning') return 2
  if (vehicle.current_status === 'moving') return 3
  if (vehicle.current_status === 'charging') return 4
  return 5
}

export function sortByPriority(
  vehicles: Vehicle[],
  latestAnomalies: Map<string, Anomaly>,
): Vehicle[] {
  return [...vehicles].sort((a, b) => {
    const pa = priority(a, latestAnomalies.get(a.vehicle_id))
    const pb = priority(b, latestAnomalies.get(b.vehicle_id))
    if (pa !== pb) return pa - pb
    return naturalCompareVehicleId(a.vehicle_id, b.vehicle_id)
  })
}

// "v-2" should sort before "v-10". Lex comparison would put v-10 first.
function naturalCompareVehicleId(a: string, b: string): number {
  const numA = extractTrailingNumber(a)
  const numB = extractTrailingNumber(b)
  if (numA !== null && numB !== null) return numA - numB
  return a.localeCompare(b)
}

function extractTrailingNumber(id: string): number | null {
  const match = /(\d+)$/.exec(id)
  const captured = match?.[1]
  if (captured === undefined) return null
  return Number.parseInt(captured, 10)
}
