import clsx from 'clsx'

interface Props {
  pct: number | null
}

export function BatteryBar({ pct }: Props) {
  if (pct === null) {
    return <span className="text-xs text-slate-400">no telemetry</span>
  }

  const clamped = Math.max(0, Math.min(100, pct))
  let fill = 'bg-emerald-500'
  if (clamped < 20) fill = 'bg-rose-500'
  else if (clamped < 50) fill = 'bg-amber-500'

  return (
    <div className="flex items-center gap-2">
      <div className="h-1.5 flex-1 overflow-hidden rounded-full bg-slate-200">
        <div
          className={clsx('h-full transition-all', fill)}
          style={{ width: `${clamped}%` }}
          aria-label={`battery ${clamped}%`}
        />
      </div>
      <span className="w-9 text-right text-xs font-medium tabular-nums text-slate-600">
        {clamped}%
      </span>
    </div>
  )
}
