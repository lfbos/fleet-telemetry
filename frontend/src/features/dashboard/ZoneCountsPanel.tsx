import { useGetZoneCountsQuery } from '@/features/zones/zonesApi'

const POLL_MS = 2000

export function ZoneCountsPanel() {
  const { data, isLoading, error } = useGetZoneCountsQuery(undefined, {
    pollingInterval: POLL_MS,
  })

  if (isLoading || data === undefined) {
    return (
      <div className="rounded-md border border-slate-200 bg-white p-4 text-sm text-slate-500">
        Loading zones…
      </div>
    )
  }
  if (error !== undefined) {
    return (
      <div className="rounded-md border border-rose-200 bg-rose-50 p-4 text-sm text-rose-700">
        Could not load zones.
      </div>
    )
  }

  return (
    <div className="rounded-md border border-slate-200 bg-white p-4">
      <ul className="divide-y divide-slate-100">
        {data.zones.map((zone) => (
          <li
            key={zone.zone_id}
            className="flex items-center justify-between py-1.5 text-sm"
          >
            <span className="font-mono text-slate-700">{zone.zone_id}</span>
            <span className="font-mono text-sm font-semibold tabular-nums text-slate-900">
              {zone.entry_count}
            </span>
          </li>
        ))}
      </ul>
    </div>
  )
}
