import clsx from 'clsx'

import { useGetAnomaliesQuery } from '@/features/anomalies/anomaliesApi'
import type {
  Anomaly,
  AnomalySeverity,
} from '@/features/anomalies/types'
import { relativeTime } from '@/lib/time'

const POLL_MS = 2000
const FEED_LIMIT = 20

const SEVERITY_DOT: Record<AnomalySeverity, string> = {
  info: 'bg-sky-500',
  warning: 'bg-amber-500',
  critical: 'bg-rose-500',
}

export function RecentAnomaliesPanel() {
  const { data, isLoading, error } = useGetAnomaliesQuery(
    { limit: FEED_LIMIT },
    { pollingInterval: POLL_MS },
  )

  if (isLoading || data === undefined) {
    return <Frame>Loading anomalies…</Frame>
  }
  if (error !== undefined) {
    return (
      <Frame className="border-rose-200 bg-rose-50 text-rose-700">
        Could not load anomalies.
      </Frame>
    )
  }
  if (data.anomalies.length === 0) {
    return <Frame>No anomalies in view.</Frame>
  }

  return (
    <div className="rounded-md border border-slate-200 bg-white">
      <ul className="divide-y divide-slate-100">
        {data.anomalies.map((anomaly) => (
          <AnomalyRow key={anomaly.id} anomaly={anomaly} />
        ))}
      </ul>
    </div>
  )
}

function AnomalyRow({ anomaly }: { anomaly: Anomaly }) {
  return (
    <li className="flex items-center gap-2 px-3 py-2 text-xs">
      <span
        className={clsx(
          'h-2 w-2 shrink-0 rounded-full',
          SEVERITY_DOT[anomaly.severity],
        )}
        aria-label={anomaly.severity}
      />
      <span className="font-mono font-semibold text-slate-800">
        {anomaly.vehicle_id}
      </span>
      <span className="truncate text-slate-600">
        {anomaly.type.replaceAll('_', ' ')}
      </span>
      <span className="ml-auto shrink-0 text-slate-400">
        {relativeTime(anomaly.detected_at)}
      </span>
    </li>
  )
}

function Frame({
  children,
  className,
}: {
  children: React.ReactNode
  className?: string
}) {
  return (
    <div
      className={clsx(
        'rounded-md border border-slate-200 bg-white p-4 text-sm text-slate-500',
        className,
      )}
    >
      {children}
    </div>
  )
}
