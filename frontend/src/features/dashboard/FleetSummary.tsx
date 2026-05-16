import clsx from 'clsx'

import { useGetFleetStateQuery } from '@/features/fleet/fleetApi'
import type { VehicleStatus } from '@/features/fleet/types'

const POLL_MS = 2000

const STATUS_ORDER: VehicleStatus[] = ['idle', 'moving', 'charging', 'fault']

const STATUS_STYLES: Record<VehicleStatus, string> = {
  idle: 'bg-slate-100 text-slate-700 ring-slate-200',
  moving: 'bg-sky-50 text-sky-700 ring-sky-200',
  charging: 'bg-emerald-50 text-emerald-700 ring-emerald-200',
  fault: 'bg-rose-50 text-rose-700 ring-rose-200',
}

export function FleetSummary() {
  const { data, isLoading, error } = useGetFleetStateQuery(undefined, {
    pollingInterval: POLL_MS,
  })

  if (isLoading || data === undefined) {
    return <PlaceholderChips />
  }
  if (error !== undefined) {
    return (
      <div className="text-sm text-rose-700">Could not load fleet state.</div>
    )
  }

  return (
    <div className="flex flex-wrap items-center gap-2">
      {STATUS_ORDER.map((status) => (
        <span
          key={status}
          className={clsx(
            'inline-flex items-baseline gap-1.5 rounded-full px-3 py-1 text-sm ring-1 ring-inset',
            STATUS_STYLES[status],
          )}
        >
          <span className="font-medium">{status}</span>
          <span className="font-mono text-base font-semibold tabular-nums">
            {data.counts[status]}
          </span>
        </span>
      ))}
      <span className="ml-auto text-sm text-slate-500">
        total <span className="font-mono font-semibold text-slate-700">{data.total}</span>
      </span>
    </div>
  )
}

function PlaceholderChips() {
  return (
    <div className="flex flex-wrap items-center gap-2">
      {STATUS_ORDER.map((status) => (
        <span
          key={status}
          className="inline-flex items-baseline gap-1.5 rounded-full bg-slate-100 px-3 py-1 text-sm text-slate-400 ring-1 ring-inset ring-slate-200"
        >
          <span>{status}</span>
          <span className="font-mono">—</span>
        </span>
      ))}
    </div>
  )
}
