export type ControllerMode = 'adaptive' | 'fixed_time'

export type SignalPhase =
  | 'north_south_green'
  | 'north_south_yellow'
  | 'east_west_green'
  | 'east_west_yellow'

export type Direction = 'north' | 'south' | 'east' | 'west'
export type CorridorAxis = 'east_west' | 'north_south'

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

export interface JunctionState {
  junction_id: string
  name: string
  phase: SignalPhase
  remaining_seconds: number
  direction_counts: Record<Direction, number>
  total_waiting: number
  throughput: number
  average_waiting_time: number
}

export interface CorridorState {
  elapsed_seconds: number
  emergency_active: boolean
  emergency_axis: CorridorAxis | null
  total_waiting: number
  total_throughput: number
  junctions: JunctionState[]
}

export interface DetectionAnalysisResult {
  direction: Direction
  vehicle_count: number
  density: 'low' | 'moderate' | 'high'
  recommended_green_seconds: number
  class_counts: Record<string, number>
  detections: Array<{
    class_name: string
    confidence: number
    bounding_box: number[]
  }>
  detector_backend: 'yolo' | 'count_estimator'
  applied_to_simulation: boolean
}

const API_BASE =
  (import.meta.env.VITE_API_URL as string | undefined) ?? 'http://127.0.0.1:8000'

async function requestJson<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: { 'Content-Type': 'application/json' },
    ...init,
  })
  const data = (await response.json()) as T & { error?: string }
  if (!response.ok) {
    throw new Error(data.error ?? `API error (${response.status})`)
  }
  return data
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

export function fetchCorridorState(): Promise<CorridorState> {
  return requestJson<CorridorState>('/api/corridor')
}

export function stepCorridor(seconds = 1): Promise<CorridorState> {
  return requestJson<CorridorState>('/api/corridor/step', {
    method: 'POST',
    body: JSON.stringify({ seconds }),
  })
}

export function setCorridorEmergency(
  active: boolean,
  axis: CorridorAxis = 'east_west',
): Promise<CorridorState> {
  return requestJson<CorridorState>('/api/corridor/emergency', {
    method: 'POST',
    body: JSON.stringify({ active, axis }),
  })
}

export function resetCorridor(): Promise<CorridorState> {
  return requestJson<CorridorState>('/api/corridor/reset', {
    method: 'POST',
    body: JSON.stringify({}),
  })
}

export function analyzeDetection(payload: {
  image_base64?: string
  vehicle_count?: number
  direction?: Direction
  apply_to_simulation?: boolean
}): Promise<DetectionAnalysisResult> {
  return requestJson<DetectionAnalysisResult>('/api/detect', {
    method: 'POST',
    body: JSON.stringify(payload),
  })
}
