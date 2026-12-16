import { useCallback, useEffect, useState, type ChangeEvent } from 'react'
import {
  Activity,
  Ambulance,
  BarChart3,
  Brain,
  CarFront,
  CirclePlay,
  Clock3,
  Gauge,
  LayoutDashboard,
  Map,
  Moon,
  RotateCcw,
  Settings,
  ShieldCheck,
  Sun,
  Upload,
  Wifi,
} from 'lucide-react'
import './App.css'
import TrafficIntersection from './TrafficIntersection'
import {
  addVehicles,
  analyzeDetection,
  fetchComparison,
  fetchCorridorState,
  fetchState,
  resetCorridor,
  resetSimulation,
  setCorridorEmergency,
  stepCorridor,
  stepSimulation,
  type ComparisonResponse,
  type ControllerMode,
  type CorridorAxis,
  type CorridorState,
  type DetectionAnalysisResult,
  type Direction,
  type SimulationState,
} from './api'

function App() {
  const [page, setPage] = useState('Overview')
  const [dark, setDark] = useState(true)
  const [running, setRunning] = useState(false)
  const [connected, setConnected] = useState(false)
  const [simState, setSimState] = useState<SimulationState | null>(null)
  const [comparison, setComparison] = useState<ComparisonResponse | null>(null)
  const [corridor, setCorridor] = useState<CorridorState | null>(null)
  const [detectDirection, setDetectDirection] = useState<Direction>('east')
  const [sampleCount, setSampleCount] = useState(12)
  const [applyToSim, setApplyToSim] = useState(true)
  const [detectionResult, setDetectionResult] =
    useState<DetectionAnalysisResult | null>(null)
  const [detectionError, setDetectionError] = useState<string | null>(null)

  const syncState = useCallback(async () => {
    try {
      const [nextSim, nextCorridor] = await Promise.all([
        fetchState(),
        fetchCorridorState(),
      ])
      setSimState(nextSim)
      setCorridor(nextCorridor)
      setConnected(true)
    } catch {
      setConnected(false)
    }
  }, [])

  useEffect(() => {
    void syncState()
  }, [syncState])

  useEffect(() => {
    if (!simState?.scenario || !connected) return
    void fetchComparison(simState.scenario)
      .then(setComparison)
      .catch(() => {})
  }, [simState?.scenario, connected])

  useEffect(() => {
    if (!running || !connected) return
    const timer = window.setInterval(() => {
      void Promise.all([stepSimulation(1), stepCorridor(1)])
        .then(([nextSim, nextCorridor]) => {
          setSimState(nextSim)
          setCorridor(nextCorridor)
        })
        .catch(() => setConnected(false))
    }, 1000)
    return () => window.clearInterval(timer)
  }, [running, connected])

  const handleModeChange = async (mode: ControllerMode) => {
    try {
      const next = await resetSimulation(mode, simState?.scenario)
      setSimState(next)
      setConnected(true)
    } catch {
      setConnected(false)
    }
  }

  const handleScenarioChange = async (scenario: string) => {
    try {
      const next = await resetSimulation(simState?.mode, scenario)
      setSimState(next)
      setConnected(true)
    } catch {
      setConnected(false)
    }
  }

  const handleReset = async () => {
    setRunning(false)
    try {
      const [nextSim, nextCorridor] = await Promise.all([
        resetSimulation(simState?.mode, simState?.scenario),
        resetCorridor(),
      ])
      setSimState(nextSim)
      setCorridor(nextCorridor)
      setConnected(true)
    } catch {
      setConnected(false)
    }
  }

  const handleAddVehicle = async (direction: Direction) => {
    try {
      const next = await addVehicles(direction, 5)
      setSimState(next)
    } catch {
      setConnected(false)
    }
  }

  const handleEmergencyToggle = async (axis: CorridorAxis) => {
    if (!corridor) return
    try {
      const next = await setCorridorEmergency(!corridor.emergency_active, axis)
      setCorridor(next)
    } catch {
      setConnected(false)
    }
  }

  const handleImageUpload = (event: ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0]
    if (!file) return
    setDetectionError(null)
    const reader = new FileReader()
    reader.onload = async () => {
      try {
        const result = await analyzeDetection({
          image_base64: String(reader.result),
          direction: detectDirection,
          apply_to_simulation: applyToSim,
        })
        setDetectionResult(result)
        if (applyToSim) {
          void syncState()
        }
      } catch (err) {
        setDetectionError(
          err instanceof Error ? err.message : 'Image detection failed.',
        )
      }
    }
    reader.readAsDataURL(file)
  }

  const handleCountEstimate = async () => {
    setDetectionError(null)
    try {
      const result = await analyzeDetection({
        vehicle_count: sampleCount,
        direction: detectDirection,
        apply_to_simulation: applyToSim,
      })
      setDetectionResult(result)
      if (applyToSim) {
        void syncState()
      }
    } catch (err) {
      setDetectionError(
        err instanceof Error ? err.message : 'Estimation failed.',
      )
    }
  }

  const nav = [
    { name: 'Overview', icon: LayoutDashboard },
    { name: 'Traffic World', icon: Map },
    { name: 'Simulation Lab', icon: CirclePlay },
    { name: 'Analytics', icon: BarChart3 },
    { name: 'AI Insights', icon: Brain },
    { name: 'Settings', icon: Settings },
  ]

  const throughput = simState ? simState.throughput : 1284
  const avgWait = simState ? simState.average_waiting_time : 4.8
  const waitingVehicles = simState ? simState.total_waiting : 46
  const congestionPct = Math.min(100, Math.round((waitingVehicles / 60) * 100))

  return (
    <div className={dark ? 'app dark' : 'app light'}>
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-icon"><Activity size={22} /></div>
          <div><strong>TRAFFIC<span>AI</span></strong><small>INTELLIGENCE PLATFORM</small></div>
        </div>
        <div className="workspace-label">WORKSPACE</div>
        <nav>
          {nav.map(({ name, icon: Icon }) => (
            <button
              key={name}
              className={page === name ? 'nav-item active' : 'nav-item'}
              onClick={() => setPage(name)}
            >
              <Icon size={18} />
              <span>{name}</span>
              {name === 'AI Insights' && <i className="nav-dot" />}
            </button>
          ))}
        </nav>
        <div className="sidebar-bottom">
          <div className="system-status">
            <span className="status-dot" />
            <div>
              <strong>{connected ? 'Backend connected' : 'Offline demo mode'}</strong>
              <small>{connected ? `t=${simState?.elapsed_seconds ?? 0}s · ${simState?.mode}` : 'Start python -m traffic_system.server'}</small>
            </div>
          </div>
          <div className="version">AI TRAFFIC SYSTEM · V3</div>
        </div>
      </aside>

      <main className="main">
        <header className="topbar">
          <div className="breadcrumb">Workspace <span>/</span> <strong>{page}</strong></div>
          <div className="top-actions">
            {connected && simState && (
              <>
                <select
                  aria-label="Controller mode"
                  value={simState.mode}
                  onChange={e => void handleModeChange(e.target.value as ControllerMode)}
                  style={{ padding: '6px 10px', borderRadius: 8, background: 'transparent', color: 'inherit', border: '1px solid rgba(148,163,184,0.3)' }}
                >
                  <option value="adaptive">Adaptive Signal</option>
                  <option value="fixed_time">Fixed-Time Baseline</option>
                </select>
                <select
                  aria-label="Traffic scenario"
                  value={simState.scenario}
                  onChange={e => void handleScenarioChange(e.target.value)}
                  style={{ padding: '6px 10px', borderRadius: 8, background: 'transparent', color: 'inherit', border: '1px solid rgba(148,163,184,0.3)' }}
                >
                  {simState.available_scenarios.map(name => (
                    <option key={name} value={name}>{name.replace(/_/g, ' ')}</option>
                  ))}
                </select>
              </>
            )}
            <div className="env-chip">
              <span className="status-dot" /> {connected ? 'LIVE SIMULATION' : 'DEMO ENVIRONMENT'}
            </div>
            <button className="icon-button" aria-label="Toggle theme" onClick={() => setDark(!dark)}>
              {dark ? <Sun size={18} /> : <Moon size={18} />}
            </button>
            <div className="avatar">AT</div>
          </div>
        </header>

        <div className="content">
          <section className="page-heading">
            <div>
              <div className="eyebrow"><span className="eyebrow-line" /> TRAFFIC OPERATIONS</div>
              <h1>{page === 'Overview' ? 'Traffic Overview' : page === 'Traffic World' ? '3-Junction Emergency Corridor' : page === 'AI Insights' ? 'AI Detection & Signal Advisor' : page}</h1>
              <p>
                {page === 'Traffic World'
                  ? 'Multi-intersection arterial corridor with ambulance green-wave priority.'
                  : page === 'AI Insights'
                    ? 'Upload a traffic frame or test vehicle counts to get density classification and adaptive green-light timing.'
                    : connected
                      ? `Connected to Python simulation engine (${simState?.scenario.replace(/_/g, ' ')}, ${simState?.mode.replace(/_/g, ' ')} controller).`
                      : 'Run `python -m traffic_system.server` to stream live Python simulation data.'}
              </p>
            </div>
            <div style={{ display: 'flex', gap: 10 }}>
              {connected && (
                <button className="icon-button" onClick={() => void handleReset()} title="Reset simulation" aria-label="Reset simulation">
                  <RotateCcw size={17} />
                </button>
              )}
              <button className={running ? 'primary-button running' : 'primary-button'} onClick={() => setRunning(!running)}>
                {running ? <><Activity size={17} /> Stop simulation</> : <><CirclePlay size={17} /> {connected ? 'Run simulation' : 'Run demo'}</>}
              </button>
            </div>
          </section>

          {page === 'Traffic World' ? (
            <section className="panel" style={{ padding: 24 }}>
              <div className="panel-heading">
                <div>
                  <h2>Arterial Corridor (3 Connected Junctions)</h2>
                  <p>
                    {corridor
                      ? `Elapsed: ${corridor.elapsed_seconds}s · Total Waiting: ${corridor.total_waiting} · Total Throughput: ${corridor.total_throughput}`
                      : 'Start Python backend to control the 3-junction corridor.'}
                  </p>
                </div>
                {corridor && (
                  <button
                    className={corridor.emergency_active ? 'primary-button running' : 'primary-button'}
                    onClick={() => void handleEmergencyToggle('east_west')}
                  >
                    <Ambulance size={17} />
                    {corridor.emergency_active ? 'Clear Emergency Corridor' : 'Trigger Ambulance Green Wave'}
                  </button>
                )}
              </div>
              {corridor ? (
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(240px, 1fr))', gap: 16, marginTop: 16 }}>
                  {corridor.junctions.map(junction => (
                    <article key={junction.junction_id} className="metric-card">
                      <div className="metric-top">
                        <span>{junction.name} ({junction.junction_id})</span>
                        <span className="demo-tag">{junction.phase.replace(/_/g, ' ')}</span>
                      </div>
                      <div className="metric-value">{junction.total_waiting} <small>waiting</small></div>
                      <p style={{ fontSize: 13, opacity: 0.8, margin: '6px 0' }}>
                        N:{junction.direction_counts.north} · S:{junction.direction_counts.south} · E:{junction.direction_counts.east} · W:{junction.direction_counts.west}
                      </p>
                      <div className="metric-foot">
                        <span>Throughput: {junction.throughput}</span>
                        <span>Avg wait: {junction.average_waiting_time}s</span>
                      </div>
                    </article>
                  ))}
                </div>
              ) : (
                <p style={{ opacity: 0.75, marginTop: 12 }}>Backend offline. Start `python -m traffic_system.server` to view live corridor junctions.</p>
              )}
            </section>
          ) : page === 'AI Insights' ? (
            <section className="dashboard-grid">
              <article className="panel" style={{ padding: 24 }}>
                <div className="panel-heading">
                  <div>
                    <h2>Traffic Image / Frame Analysis</h2>
                    <p>Detect vehicles with YOLO (if installed) or test density thresholds directly.</p>
                  </div>
                  <Upload size={18} className="muted-icon" />
                </div>
                <div style={{ display: 'flex', flexDirection: 'column', gap: 14, marginTop: 16 }}>
                  <label style={{ display: 'flex', flexDirection: 'column', gap: 6, fontSize: 13 }}>
                    Target Approach Direction
                    <select
                      value={detectDirection}
                      onChange={e => setDetectDirection(e.target.value as Direction)}
                      style={{ padding: '8px 10px', borderRadius: 8, background: 'transparent', color: 'inherit', border: '1px solid rgba(148,163,184,0.3)' }}
                    >
                      <option value="north">North</option>
                      <option value="south">South</option>
                      <option value="east">East</option>
                      <option value="west">West</option>
                    </select>
                  </label>
                  <label style={{ display: 'flex', alignItems: 'center', gap: 8, fontSize: 13 }}>
                    <input
                      type="checkbox"
                      checked={applyToSim}
                      onChange={e => setApplyToSim(e.target.checked)}
                    />
                    Inject detected vehicles into live simulation
                  </label>
                  <label style={{ display: 'flex', flexDirection: 'column', gap: 6, fontSize: 13 }}>
                    Upload Traffic Image (`.jpg` / `.png` — uses YOLO when `ultralytics` is installed)
                    <input type="file" accept="image/*" onChange={handleImageUpload} disabled={!connected} />
                  </label>
                  <div style={{ borderTop: '1px solid rgba(148,163,184,0.2)', paddingTop: 12 }}>
                    <label style={{ display: 'flex', flexDirection: 'column', gap: 6, fontSize: 13 }}>
                      Quick Density & Signal Recommendation Test (Vehicle Count: {sampleCount})
                      <input
                        type="range"
                        min={0}
                        max={30}
                        value={sampleCount}
                        onChange={e => setSampleCount(Number(e.target.value))}
                      />
                    </label>
                    <button
                      className="primary-button"
                      style={{ marginTop: 10 }}
                      onClick={() => void handleCountEstimate()}
                      disabled={!connected}
                    >
                      <Brain size={16} /> Analyze & Recommend Signal Timing
                    </button>
                  </div>
                  {detectionError && (
                    <p style={{ color: '#f87171', fontSize: 13 }}>{detectionError}</p>
                  )}
                </div>
              </article>

              <article className="panel" style={{ padding: 24 }}>
                <div className="panel-heading">
                  <div>
                    <h2>Detection & Signal Output</h2>
                    <p>Density classification and recommended green-phase duration</p>
                  </div>
                  <Brain size={18} className="muted-icon" />
                </div>
                {detectionResult ? (
                  <div style={{ display: 'flex', flexDirection: 'column', gap: 12, marginTop: 16 }}>
                    <div className="metric-value">{detectionResult.vehicle_count} <small>vehicles ({detectionResult.density.toUpperCase()})</small></div>
                    <p>Recommended Green Light: <strong>{detectionResult.recommended_green_seconds} seconds</strong> for <strong>{detectionResult.direction}</strong></p>
                    <p style={{ fontSize: 13, opacity: 0.8 }}>
                      Backend: {detectionResult.detector_backend} · Applied to simulation: {detectionResult.applied_to_simulation ? 'Yes' : 'No'}
                    </p>
                    {Object.keys(detectionResult.class_counts).length > 0 && (
                      <p style={{ fontSize: 13 }}>
                        Classes: {Object.entries(detectionResult.class_counts).map(([k, v]) => `${k}: ${v}`).join(', ')}
                      </p>
                    )}
                  </div>
                ) : (
                  <p style={{ opacity: 0.75, marginTop: 16 }}>
                    {connected ? 'Upload an image or run a vehicle-count analysis to see recommendations.' : 'Start Python backend to run detection analysis.'}
                  </p>
                )}
              </article>
            </section>
          ) : (
            <>
              <section className="notice">
                <div className="notice-icon"><ShieldCheck size={18} /></div>
                <div>
                  <strong>{connected ? 'Live Python Simulation Active' : 'Offline Demo Mode'}</strong>
                  <p>
                    {connected
                      ? `Elapsed: ${simState?.elapsed_seconds ?? 0}s · Current phase: ${simState?.phase.replace(/_/g, ' ')} (${simState?.remaining_seconds ?? 0}s remaining).`
                      : 'Backend not detected on http://127.0.0.1:8000. Showing illustrative demo values.'}
                  </p>
                </div>
                <span className="demo-tag">{connected ? 'LIVE API' : 'MOCK DATA'}</span>
              </section>

              <section className="metrics">
                <article className="metric-card">
                  <div className="metric-top"><span>Processed throughput</span><div className="metric-icon blue"><CarFront size={19} /></div></div>
                  <div className="metric-value">{throughput} <small>{connected ? 'vehicles' : 'veh/hr'}</small></div>
                  <div className="metric-foot"><span className="metric-neutral">{connected ? 'LIVE' : 'DEMO VALUE'}</span><span>Cumulative cleared</span></div>
                  <div className="sparkline blue-line"><i/><i/><i/><i/><i/><i/><i/><i/><i/><i/><i/><i/></div>
                </article>
                <article className="metric-card">
                  <div className="metric-top"><span>Avg. waiting time</span><div className="metric-icon violet"><Clock3 size={19} /></div></div>
                  <div className="metric-value">{avgWait} <small>{connected ? 'sec' : 'min'}</small></div>
                  <div className="metric-foot"><span className="metric-neutral">{connected ? 'LIVE' : 'DEMO VALUE'}</span><span>Across queued vehicles</span></div>
                  <div className="sparkline violet-line"><i/><i/><i/><i/><i/><i/><i/><i/><i/><i/><i/><i/></div>
                </article>
                <article className="metric-card">
                  <div className="metric-top"><span>Waiting vehicles</span><div className="metric-icon amber"><Gauge size={19} /></div></div>
                  <div className="metric-value">{waitingVehicles}<small> queued</small></div>
                  <div className="metric-foot"><span className="metric-neutral">{congestionPct}% load</span><span>4-way total</span></div>
                  <div className="progress"><span style={{ width: `${congestionPct}%` }} /></div>
                </article>
                <article className="metric-card">
                  <div className="metric-top"><span>Simulation state</span><div className="metric-icon green"><Activity size={19} /></div></div>
                  <div className="metric-value">{running ? '1' : '0'} <small>running</small></div>
                  <div className="metric-foot"><span className={running ? 'state-running' : 'metric-neutral'}>{running ? 'RUNNING' : 'PAUSED'}</span><span>{simState?.mode ?? 'demo'}</span></div>
                  <div className="progress green-progress"><span style={{ width: running ? '100%' : '0%' }} /></div>
                </article>
              </section>

              <section className="dashboard-grid">
                <article className="panel network-panel">
                  <div className="panel-heading">
                    <div>
                      <h2>Network visualization</h2>
                      <p>{connected ? 'Live 4-way intersection queues & signals' : 'Illustrative intersection · Not a live map'}</p>
                    </div>
                    <span className="panel-label"><span className="status-dot" /> {connected ? 'LIVE' : 'PREVIEW'}</span>
                  </div>
                  <TrafficIntersection
                    running={running}
                    connected={connected}
                    livePhase={simState?.phase}
                    remainingSeconds={simState?.remaining_seconds}
                    directionCounts={simState?.direction_counts}
                    onAddVehicle={dir => void handleAddVehicle(dir)}
                  />
                  <div className="map-legend">
                    <span><i className="legend-dot green-dot" /> Green</span>
                    <span><i className="legend-dot yellow-dot" /> Yellow</span>
                    <span><i className="legend-dot red-dot" /> Red</span>
                  </div>
                </article>

                <article className="panel activity-panel">
                  <div className="panel-heading">
                    <div>
                      <h2>{comparison ? 'Fixed-Time vs Adaptive (120s)' : 'System activity'}</h2>
                      <p>{comparison ? `Scenario: ${comparison.scenario.replace(/_/g, ' ')}` : 'Local application events'}</p>
                    </div>
                    <Wifi size={17} className="muted-icon" />
                  </div>
                  <div className="activity-list">
                    {comparison ? (
                      <>
                        <div className="activity-item">
                          <span className="activity-symbol blue"><BarChart3 size={16} /></span>
                          <div>
                            <strong>Fixed-Time Baseline</strong>
                            <p>Throughput: {comparison.results.fixed_time.throughput} · Avg wait: {comparison.results.fixed_time.average_waiting_time.toFixed(1)}s</p>
                            <small>MAX QUEUE: {comparison.results.fixed_time.max_queue_length}</small>
                          </div>
                        </div>
                        <div className="activity-item">
                          <span className="activity-symbol green"><Brain size={16} /></span>
                          <div>
                            <strong>Adaptive Controller</strong>
                            <p>Throughput: {comparison.results.adaptive.throughput} · Avg wait: {comparison.results.adaptive.average_waiting_time.toFixed(1)}s</p>
                            <small>MAX QUEUE: {comparison.results.adaptive.max_queue_length}</small>
                          </div>
                        </div>
                      </>
                    ) : (
                      <>
                        <div className="activity-item"><span className="activity-symbol green"><ShieldCheck size={16} /></span><div><strong>Frontend initialized</strong><p>Dashboard components loaded</p><small>SESSION START</small></div></div>
                        <div className="activity-item"><span className="activity-symbol amber"><Map size={16} /></span><div><strong>Waiting for backend API</strong><p>Run python -m traffic_system.server</p><small>LOCALHOST:8000</small></div></div>
                      </>
                    )}
                  </div>
                </article>
              </section>
            </>
          )}

          <footer>
            <span>AI TRAFFIC SYSTEM <span className="footer-separator">/</span> V3 DASHBOARD</span>
            <span><span className="status-dot" /> {connected ? 'CONNECTED TO PYTHON ENGINE' : 'OFFLINE DEMO MODE'}</span>
          </footer>
        </div>
      </main>
    </div>
  )
}

export default App
