import { useMemo, useState } from 'react'

import {
  latestAnomalyByVehicle,
  useGetAnomaliesQuery,
} from '@/features/anomalies/anomaliesApi'
import { useGetVehiclesQuery } from '@/features/fleet/fleetApi'

import { VehicleCard } from './VehicleCard'
import { VehicleFilterBar, type VehicleFilter } from './VehicleFilterBar'
import { applyFilters } from './applyFilters'
import { sortByPriority } from './sortVehicles'

const POLL_MS = 2000
const SKELETON_COUNT = 10

export function VehicleGrid() {
  const vehiclesQuery = useGetVehiclesQuery(undefined, {
    pollingInterval: POLL_MS,
  })
  const anomaliesQuery = useGetAnomaliesQuery(undefined, {
    pollingInterval: POLL_MS,
  })

  const [filter, setFilter] = useState<VehicleFilter>('active')
  const [search, setSearch] = useState('')

  const anomalies = useMemo(
    () => anomaliesQuery.data?.anomalies ?? [],
    [anomaliesQuery.data],
  )
  const latestByVehicle = useMemo(
    () => latestAnomalyByVehicle(anomalies),
    [anomalies],
  )

  const allVehicles = useMemo(
    () => vehiclesQuery.data?.vehicles ?? [],
    [vehiclesQuery.data],
  )
  const sorted = useMemo(
    () => sortByPriority(allVehicles, latestByVehicle),
    [allVehicles, latestByVehicle],
  )
  const visible = useMemo(
    () => applyFilters(sorted, latestByVehicle, filter, search),
    [sorted, latestByVehicle, filter, search],
  )

  if (vehiclesQuery.isLoading) {
    return <SkeletonGrid />
  }
  if (vehiclesQuery.error !== undefined || vehiclesQuery.data === undefined) {
    return <PanelError label="vehicles" />
  }

  return (
    <div>
      <VehicleFilterBar
        filter={filter}
        search={search}
        onFilterChange={setFilter}
        onSearchChange={setSearch}
        visibleCount={visible.length}
        totalCount={allVehicles.length}
      />
      {visible.length === 0 ? (
        <EmptyState />
      ) : (
        <div className="grid grid-cols-2 gap-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5">
          {visible.map((vehicle) => (
            <VehicleCard
              key={vehicle.vehicle_id}
              vehicle={vehicle}
              latestAnomaly={latestByVehicle.get(vehicle.vehicle_id)}
            />
          ))}
        </div>
      )}
    </div>
  )
}

function SkeletonGrid() {
  return (
    <div className="grid grid-cols-2 gap-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5">
      {Array.from({ length: SKELETON_COUNT }).map((_, i) => (
        <div
          key={i}
          className="h-[88px] animate-pulse rounded-md border border-slate-200 bg-slate-100"
          aria-hidden
        />
      ))}
    </div>
  )
}

function EmptyState() {
  return (
    <div className="rounded-md border border-dashed border-slate-200 bg-white p-6 text-center text-sm text-slate-500">
      No vehicles match this filter.
    </div>
  )
}

function PanelError({ label }: { label: string }) {
  return (
    <div className="rounded-md border border-rose-200 bg-rose-50 p-6 text-sm text-rose-700">
      Could not load {label}. Check the backend connection.
    </div>
  )
}
