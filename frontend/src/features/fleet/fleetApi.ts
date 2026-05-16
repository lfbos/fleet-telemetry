import { baseApi } from '@/lib/baseApi'

import type { FleetState, VehicleListOut } from './types'

export const fleetApi = baseApi.injectEndpoints({
  endpoints: (builder) => ({
    getFleetState: builder.query<FleetState, void>({
      query: () => 'fleet/state',
    }),
    getVehicles: builder.query<VehicleListOut, void>({
      query: () => 'vehicles',
    }),
  }),
})

export const { useGetFleetStateQuery, useGetVehiclesQuery } = fleetApi
