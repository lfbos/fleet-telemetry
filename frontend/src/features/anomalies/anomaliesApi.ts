import { baseApi } from '@/lib/baseApi'

import type { Anomaly, AnomalyListOut } from './types'

export const anomaliesApi = baseApi.injectEndpoints({
  endpoints: (builder) => ({
    getAnomalies: builder.query<AnomalyListOut, { limit?: number } | void>({
      query: (args: { limit?: number } | void) => {
        const limit = args?.limit ?? 200
        return `anomalies?limit=${limit}`
      },
    }),
  }),
})

export const { useGetAnomaliesQuery } = anomaliesApi

/**
 * Reduce a flat anomaly list (sorted desc by detected_at on the server)
 * to the most recent anomaly per vehicle. O(n) single pass — relies on
 * the server-side ordering rather than re-sorting.
 */
export function latestAnomalyByVehicle(
  anomalies: Anomaly[],
): Map<string, Anomaly> {
  const seen = new Map<string, Anomaly>()
  for (const anomaly of anomalies) {
    if (!seen.has(anomaly.vehicle_id)) {
      seen.set(anomaly.vehicle_id, anomaly)
    }
  }
  return seen
}
