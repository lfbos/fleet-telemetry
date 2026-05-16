import clsx from 'clsx'

import type { VehicleStatus } from '@/features/fleet/types'

const STATUS_STYLES: Record<VehicleStatus, { dot: string; text: string }> = {
  idle: { dot: 'bg-slate-400', text: 'text-slate-600' },
  moving: { dot: 'bg-sky-500', text: 'text-sky-700' },
  charging: { dot: 'bg-emerald-500', text: 'text-emerald-700' },
  fault: { dot: 'bg-rose-500', text: 'text-rose-700' },
}

interface Props {
  status: VehicleStatus
  size?: 'sm' | 'md'
}

export function StatusBadge({ status, size = 'md' }: Props) {
  const styles = STATUS_STYLES[status]
  const dotSize = size === 'sm' ? 'h-1.5 w-1.5' : 'h-2 w-2'
  const textSize = size === 'sm' ? 'text-xs' : 'text-sm'
  return (
    <span className={clsx('inline-flex items-center gap-1.5', textSize, styles.text)}>
      <span className={clsx('rounded-full', dotSize, styles.dot)} aria-hidden />
      <span className="font-medium tracking-wide">{status}</span>
    </span>
  )
}
