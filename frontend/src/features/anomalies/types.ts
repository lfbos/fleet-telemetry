export type AnomalyType =
  | 'low_battery'
  | 'overspeed'
  | 'fault_reported'
  | 'stuck'
  | 'telemetry_gap'
  | 'geofence_violation'
  | 'implausible_jump'
  | 'battery_drop_rate'

export type AnomalySeverity = 'info' | 'warning' | 'critical'

export interface Anomaly {
  id: number
  vehicle_id: string
  type: AnomalyType
  severity: AnomalySeverity
  detected_at: string
  details: Record<string, unknown>
  source_event_id: number | null
}

export interface AnomalyListOut {
  anomalies: Anomaly[]
}
