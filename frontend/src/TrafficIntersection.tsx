import { useEffect, useState } from 'react'
import { ArrowDown, ArrowLeft, ArrowRight, ArrowUp, RefreshCw } from 'lucide-react'
import type { Direction, SignalPhase } from './api'

type DemoPhase = 'north-south' | 'east-west'

const directions: ReadonlyArray<{ name: string; position: Direction }> = [
  { name: 'North', position: 'north' },
  { name: 'South', position: 'south' },
  { name: 'East', position: 'east' },
  { name: 'West', position: 'west' },
]

interface TrafficIntersectionProps {
  running: boolean
  connected?: boolean
  livePhase?: SignalPhase
  remainingSeconds?: number
  directionCounts?: Record<Direction, number>
  onAddVehicle?: (direction: Direction) => void
}

function getLightState(
  direction: Direction,
  phase: SignalPhase | DemoPhase,
): 'green' | 'yellow' | 'red' {
  const isNorthSouth = direction === 'north' || direction === 'south'
  if (phase === 'north-south') return isNorthSouth ? 'green' : 'red'
  if (phase === 'east-west') return isNorthSouth ? 'red' : 'green'

  if (phase === 'north_south_green') return isNorthSouth ? 'green' : 'red'
  if (phase === 'north_south_yellow') return isNorthSouth ? 'yellow' : 'red'
  if (phase === 'east_west_green') return isNorthSouth ? 'red' : 'green'
  return isNorthSouth ? 'red' : 'yellow'
}

export default function TrafficIntersection({
  running,
  connected = false,
  livePhase,
  remainingSeconds,
  directionCounts,
  onAddVehicle,
}: TrafficIntersectionProps) {
  const [demoPhase, setDemoPhase] = useState<DemoPhase>('north-south')

  useEffect(() => {
    if (!running || connected) return

    const timer = window.setInterval(() => {
      setDemoPhase(current => (current === 'north-south' ? 'east-west' : 'north-south'))
    }, 4000)

    return () => window.clearInterval(timer)
  }, [running, connected])

  const activePhase: SignalPhase | DemoPhase =
    connected && livePhase ? livePhase : demoPhase

  const counts: Record<Direction, number> = directionCounts ?? {
    north: 12,
    south: 8,
    east: 16,
    west: 10,
  }

  const switchDemoPhase = () => {
    setDemoPhase(current => (current === 'north-south' ? 'east-west' : 'north-south'))
  }

  return (
    <div className="traffic-scene">
      {directions.map(({ name, position }) => (
        <div
          key={position}
          className={`traffic-count count-${position}`}
          onClick={connected && onAddVehicle ? () => onAddVehicle(position) : undefined}
          style={connected && onAddVehicle ? { cursor: 'pointer' } : undefined}
          title={connected && onAddVehicle ? `Click to add 5 vehicles to ${name}` : undefined}
        >
          <strong>{name}</strong>
          <span>{counts[position]} vehicles</span>
        </div>
      ))}

      <div className="traffic-road traffic-road-horizontal" />
      <div className="traffic-road traffic-road-vertical" />
      <div className="traffic-center">
        <span className="lane-divider lane-divider-horizontal" />
        <span className="lane-divider lane-divider-vertical" />
      </div>

      {directions.map(({ name, position }) => {
        const light = getLightState(position, activePhase)
        return (
          <div
            key={name}
            className={`traffic-signal signal-${position}`}
            title={`${name}: ${light.toUpperCase()}`}
          >
            <span className={`signal-light ${light === 'green' ? 'light-green' : light === 'red' ? 'light-red' : ''}`} />
            <span className={`signal-light ${light === 'yellow' ? 'light-amber' : ''}`} />
          </div>
        )
      })}

      <div className="traffic-vehicles vehicles-north">
        <span className="traffic-car car-blue"><ArrowDown size={13} /></span>
        <span className="traffic-car car-white"><ArrowDown size={13} /></span>
        <span className="traffic-car car-amber"><ArrowDown size={13} /></span>
      </div>
      <div className="traffic-vehicles vehicles-south">
        <span className="traffic-car car-white"><ArrowUp size={13} /></span>
        <span className="traffic-car car-blue"><ArrowUp size={13} /></span>
      </div>
      <div className="traffic-vehicles vehicles-east">
        <span className="traffic-car car-amber"><ArrowLeft size={13} /></span>
        <span className="traffic-car car-white"><ArrowLeft size={13} /></span>
        <span className="traffic-car car-blue"><ArrowLeft size={13} /></span>
      </div>
      <div className="traffic-vehicles vehicles-west">
        <span className="traffic-car car-blue"><ArrowRight size={13} /></span>
        <span className="traffic-car car-white"><ArrowRight size={13} /></span>
      </div>

      <div className="traffic-phase">
        <span className={`status-dot ${running ? 'phase-active' : ''}`} />
        <span>
          {connected
            ? `${activePhase.replace(/_/g, ' ')} (${remainingSeconds ?? 0}s)`
            : running
              ? 'Automatic demo cycling'
              : 'Manual demo phase'}
        </span>
        {!connected && (
          <button
            type="button"
            onClick={switchDemoPhase}
            aria-label="Switch traffic signal phase"
            title="Switch signal phase"
          >
            <RefreshCw size={14} />
          </button>
        )}
      </div>
      <div className="traffic-scene-caption">
        {connected
          ? 'LIVE PYTHON SIMULATION · CLICK ANY DIRECTION TO ADD +5 VEHICLES'
          : 'ILLUSTRATIVE FOUR-WAY JUNCTION · START PYTHON SERVER FOR LIVE DATA'}
      </div>
    </div>
  )
}
