import { baseApi } from '@/lib/baseApi'

import type { ZoneCountsResponse } from './types'

export const zonesApi = baseApi.injectEndpoints({
  endpoints: (builder) => ({
    getZoneCounts: builder.query<ZoneCountsResponse, void>({
      query: () => 'zones/counts',
    }),
  }),
})

export const { useGetZoneCountsQuery } = zonesApi
