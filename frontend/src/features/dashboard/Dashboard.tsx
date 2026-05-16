import { useGetHealthQuery } from '@/features/health/healthApi'

import { FleetSummary } from './FleetSummary'
import { RecentAnomaliesPanel } from './RecentAnomaliesPanel'
import { VehicleGrid } from './VehicleGrid'
import { ZoneCountsPanel } from './ZoneCountsPanel'

export function Dashboard() {
  const health = useGetHealthQuery(undefined, { pollingInterval: 5000 })
  const backendOk = health.data?.status === 'ok'

  return (
    <main className="min-h-screen bg-slate-50 text-slate-900">
      <div className="mx-auto max-w-7xl px-6 py-10">
        <header className="flex items-baseline justify-between">
          <div>
            <h1 className="text-2xl font-semibold tracking-tight">
              Fleet Telemetry
            </h1>
            <p className="mt-1 text-sm text-slate-500">
              Live monitoring · polling every 2s
            </p>
          </div>
          <BackendIndicator ok={backendOk} loading={health.isLoading} />
        </header>

        <section className="mt-8">
          <FleetSummary />
        </section>

        <section className="mt-8 grid grid-cols-1 gap-6 lg:grid-cols-[2fr_1fr]">
          <div>
            <h2 className="mb-3 text-sm font-medium uppercase tracking-wider text-slate-500">
              Vehicles
            </h2>
            <VehicleGrid />
          </div>
          <div className="flex flex-col gap-6">
            <div>
              <h2 className="mb-3 text-sm font-medium uppercase tracking-wider text-slate-500">
                Recent anomalies
              </h2>
              <RecentAnomaliesPanel />
            </div>
            <div>
              <h2 className="mb-3 text-sm font-medium uppercase tracking-wider text-slate-500">
                Zone entries
              </h2>
              <ZoneCountsPanel />
            </div>
          </div>
        </section>
      </div>
    </main>
  )
}

function BackendIndicator({
  ok,
  loading,
}: {
  ok: boolean
  loading: boolean
}) {
  if (loading) {
    return <span className="text-xs text-slate-400">connecting…</span>
  }
  return (
    <span
      className={
        ok
          ? 'inline-flex items-center gap-1.5 text-xs text-emerald-700'
          : 'inline-flex items-center gap-1.5 text-xs text-rose-700'
      }
    >
      <span
        className={
          ok
            ? 'h-1.5 w-1.5 rounded-full bg-emerald-500'
            : 'h-1.5 w-1.5 rounded-full bg-rose-500'
        }
        aria-hidden
      />
      {ok ? 'backend online' : 'backend offline'}
    </span>
  )
}
