import clsx from 'clsx'

import type { VehicleStatus } from '@/features/fleet/types'

export type VehicleFilter =
  | 'active'
  | 'inactive'
  | 'all'
  | 'anomaly'
  | VehicleStatus

interface Option {
  value: VehicleFilter
  label: string
}

const OPTIONS: Option[] = [
  { value: 'active', label: 'Active' },
  { value: 'fault', label: 'Fault' },
  { value: 'anomaly', label: 'With anomaly' },
  { value: 'moving', label: 'Moving' },
  { value: 'charging', label: 'Charging' },
  { value: 'idle', label: 'Idle' },
  { value: 'inactive', label: 'Inactive' },
  { value: 'all', label: 'All' },
]

interface Props {
  filter: VehicleFilter
  search: string
  onFilterChange: (next: VehicleFilter) => void
  onSearchChange: (next: string) => void
  visibleCount: number
  totalCount: number
}

export function VehicleFilterBar({
  filter,
  search,
  onFilterChange,
  onSearchChange,
  visibleCount,
  totalCount,
}: Props) {
  return (
    <div className="mb-3 flex flex-wrap items-center gap-2">
      <div className="flex flex-wrap gap-1.5" role="group" aria-label="Filter">
        {OPTIONS.map((opt) => {
          const active = opt.value === filter
          return (
            <button
              key={opt.value}
              type="button"
              onClick={() => onFilterChange(opt.value)}
              aria-pressed={active}
              className={clsx(
                'rounded-full px-2.5 py-0.5 text-xs font-medium ring-1 transition-colors',
                active
                  ? 'bg-slate-900 text-white ring-slate-900'
                  : 'bg-white text-slate-600 ring-slate-200 hover:bg-slate-50',
              )}
            >
              {opt.label}
            </button>
          )
        })}
      </div>
      <input
        type="search"
        value={search}
        onChange={(e) => onSearchChange(e.target.value)}
        placeholder="Search id…"
        aria-label="Search vehicles by id"
        className="ml-auto w-36 rounded-md border border-slate-200 bg-white px-2 py-1 text-xs text-slate-700 placeholder:text-slate-400 focus:border-slate-400 focus:outline-none"
      />
      <span className="text-xs tabular-nums text-slate-500">
        {visibleCount}/{totalCount}
      </span>
    </div>
  )
}
