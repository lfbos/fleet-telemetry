import { baseApi } from '@/lib/baseApi'

interface HealthOut {
  status: string
}

export const healthApi = baseApi.injectEndpoints({
  endpoints: (builder) => ({
    getHealth: builder.query<HealthOut, void>({
      query: () => 'health',
    }),
  }),
})

export const { useGetHealthQuery } = healthApi
