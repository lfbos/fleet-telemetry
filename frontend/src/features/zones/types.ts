export interface Zone {
  zone_id: string
  name: string
  entry_count: number
}

export interface ZoneCountsResponse {
  zones: Zone[]
}
