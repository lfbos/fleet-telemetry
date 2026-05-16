export type VehicleStatus = 'idle' | 'moving' | 'charging' | 'fault'

export interface Vehicle {
  vehicle_id: string
  current_status: VehicleStatus
  last_seen_at: string | null
  last_lat: number | null
  last_lon: number | null
  last_battery_pct: number | null
}

export interface VehicleListOut {
  vehicles: Vehicle[]
}

export interface FleetState {
  counts: Record<VehicleStatus, number>
  total: number
}
