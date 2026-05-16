import clsx from 'clsx'

import type { Anomaly } from '@/features/anomalies/types'
import type { Vehicle } from '@/features/fleet/types'
import { relativeTime } from '@/lib/time'

import { AnomalyChip } from './AnomalyChip'
import { BatteryBar } from './BatteryBar'
import { StatusBadge } from './StatusBadge'

interface Props {
  vehicle: Vehicle
  latestAnomaly: Anomaly | undefined
}

export function VehicleCard({ vehicle, latestAnomaly }: Props) {
  const isFault = vehicle.current_status === 'fault'
  return (
    <div
      className={clsx(
        'flex flex-col gap-2 rounded-md border bg-white px-3 py-2.5 shadow-sm transition-shadow',
        isFault
          ? 'border-rose-300 ring-1 ring-rose-200'
          : 'border-slate-200 hover:shadow',
      )}
    >
      <div className="flex items-center justify-between">
        <span className="font-mono text-sm font-semibold text-slate-800">
          {vehicle.vehicle_id}
        </span>
        <StatusBadge status={vehicle.current_status} size="sm" />
      </div>
      <BatteryBar pct={vehicle.last_battery_pct} />
      <div className="flex items-center justify-between text-[11px] text-slate-500">
        <span>{relativeTime(vehicle.last_seen_at)}</span>
        {latestAnomaly !== undefined && <AnomalyChip anomaly={latestAnomaly} />}
      </div>
    </div>
  )
}
