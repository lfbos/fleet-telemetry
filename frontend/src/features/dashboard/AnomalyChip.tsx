import clsx from 'clsx'

import type {
  Anomaly,
  AnomalySeverity,
} from '@/features/anomalies/types'

const SEVERITY_STYLES: Record<AnomalySeverity, string> = {
  info: 'bg-sky-50 text-sky-700 ring-sky-200',
  warning: 'bg-amber-50 text-amber-700 ring-amber-200',
  critical: 'bg-rose-50 text-rose-700 ring-rose-200',
}

interface Props {
  anomaly: Anomaly
}

export function AnomalyChip({ anomaly }: Props) {
  const styles = SEVERITY_STYLES[anomaly.severity]
  return (
    <span
      className={clsx(
        'inline-flex items-center rounded px-1.5 py-0.5 text-[10px] font-medium ring-1 ring-inset',
        styles,
      )}
      title={`${anomaly.severity}: ${anomaly.type}`}
    >
      {anomaly.type.replaceAll('_', ' ')}
    </span>
  )
}
