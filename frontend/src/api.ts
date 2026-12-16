export type ControllerMode = 'adaptive' | 'fixed_time'

export type SignalPhase =
  | 'north_south_green'
  | 'north_south_yellow'
  | 'east_west_green'
  | 'east_west_yellow'

export type Direction = 'north' | 'south' | 'east' | 'west'

export interface SimulationState {
  mode: ControllerMode
  scenario: string
  available_scenarios: string[]
  elapsed_seconds: number
  phase: SignalPhase
  remaining_seconds: number
  direction_counts: Record<Direction, number>
  total_waiting: number
  throughput: number
  average_waiting_time: number
}

export interface ControllerComparisonResult {
  controller_name: string
  scenario_name: string
  throughput: number
  remaining_vehicles: number
  average_waiting_time: number
  max_queue_length: number
  direction_counts: Record<Direction, number>
}

export interface ComparisonResponse {
  scenario: string
  results: {
    fixed_time: ControllerComparisonResult
    adaptive: ControllerComparisonResult
  }
}

const API_BASE =
  (import.meta.env.VITE_API_URL as string | undefined) ?? 'http://127.0.0.1:8000'

async function requestJson<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: { 'Content-Type': 'application/json' },
    ...init,
  })
  if (!response.ok) {
    throw new Error(`API error (${response.status})`)
  }
  return response.json() as Promise<T>
}

export function fetchState(): Promise<SimulationState> {
  return requestJson<SimulationState>('/api/state')
}

export function stepSimulation(seconds = 1): Promise<SimulationState> {
  return requestJson<SimulationState>('/api/step', {
    method: 'POST',
    body: JSON.stringify({ seconds }),
  })
}

export function resetSimulation(
  mode?: ControllerMode,
  scenario?: string,
): Promise<SimulationState> {
  return requestJson<SimulationState>('/api/reset', {
    method: 'POST',
    body: JSON.stringify({ mode, scenario }),
  })
}

export function addVehicles(
  direction: Direction,
  count = 5,
): Promise<SimulationState> {
  return requestJson<SimulationState>('/api/vehicles', {
    method: 'POST',
    body: JSON.stringify({ direction, count }),
  })
}

export function fetchComparison(scenario: string): Promise<ComparisonResponse> {
  return requestJson<ComparisonResponse>(
    `/api/compare?scenario=${encodeURIComponent(scenario)}`,
  )
}
