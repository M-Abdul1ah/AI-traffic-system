# AI Traffic System

An AI-powered traffic management and signal control research prototype. It simulates a 4-way intersection, detects vehicles from images or video frames, compares rule-based adaptive signal control against a fixed-time baseline, and streams live simulation state to a React dashboard.

## Features

- **4-Way Traffic Simulation (`src/traffic_system/`):** Models `north`, `south`, `east`, and `west` vehicle queues, waiting times, and throughput (`models.py`, `simulation.py`, `metrics.py`).
- **Fixed-Time & Adaptive Signal Control:**
  - `SignalController` (`signals.py`): Fixed 30s green / 5s yellow baseline cycle.
  - `AdaptiveSignalController` (`adaptive.py`): Dynamically adjusts green phases based on active vs. opposing queue lengths with configurable `min_green` and `max_green` bounds.
  - `scenarios.py`: Deterministic demand scenarios (`balanced_low`, `imbalanced_east_west`, `north_south_surge`) and `compare_controllers()` benchmarking.
- **AI Vehicle Detection & Density Estimation:**
  - `VehicleDetector` (`detection.py`): Optional YOLO-based detection (`car`, `motorcycle`, `bus`, `truck`) via `ultralytics`.
  - `DensityEstimator` (`density.py`) & `VideoTrafficProcessor` (`video.py`): Frame and video analysis with per-frame counts and congestion classification (`low`, `moderate`, `high`).
- **Live Monitoring Dashboard (`frontend/`):**
  - React + TypeScript + Vite UI connected to the Python HTTP API (`server.py`).
  - Displays live queue counts, signal phases, throughput, average waiting time, scenario comparison, and interactive vehicle injection.

## Project Structure

```text
AI-traffic-system/
├── src/traffic_system/
│   ├── models.py            # Vehicle and 4-way Intersection queues
│   ├── signals.py           # Fixed-time SignalController
│   ├── adaptive.py          # Rule-based AdaptiveSignalController
│   ├── metrics.py           # Waiting time and throughput metrics
│   ├── simulation.py        # TrafficSimulation engine
│   ├── scenarios.py         # Demand scenarios and baseline comparisons
│   ├── detection_models.py  # VehicleDetection dataclass
│   ├── detection.py         # Optional YOLO VehicleDetector
│   ├── density.py           # TrafficDensity & DensityEstimator
│   ├── video.py             # VideoTrafficProcessor for frame/video analysis
│   └── server.py            # Built-in HTTP API server (port 8000)
├── tests/                   # Pytest suite (40 tests)
├── frontend/                # React + TypeScript + Vite dashboard
├── docs/                    # Architecture and development guides
├── ROADMAP.md               # Milestone tracker (V0–V4)
└── pyproject.toml           # Python package and optional extras
```

## Quick Start

### 1. Python Setup & Tests

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
# source .venv/bin/activate

pip install -e ".[dev]"
pytest -v
```

*(Optional AI extras for YOLO detection: `pip install -e ".[ai]"` and `pip install opencv-python` for video files.)*

### 2. Start the Backend API Server

```bash
python -m traffic_system.server
```

The API listens on `http://127.0.0.1:8000` with endpoints:
- `GET /api/health` — server health check
- `GET /api/state` — current simulation state and metrics
- `POST /api/step` — advance simulation (`{"seconds": 1}`)
- `POST /api/reset` — reset controller/scenario (`{"mode": "adaptive", "scenario": "imbalanced_east_west"}`)
- `POST /api/vehicles` — inject vehicles (`{"direction": "east", "count": 5}`)
- `GET /api/compare?scenario=imbalanced_east_west` — fixed-time vs. adaptive benchmark

### 3. Start the Frontend Dashboard

```bash
cd frontend
npm install
npm run dev
```

Open the local Vite URL shown in the terminal. If the Python server is running, the dashboard switches to **LIVE API** mode automatically.

## Roadmap

See [ROADMAP.md](ROADMAP.md) for milestone progress (V0–V3 implemented; V4 AI/RL experiments upcoming) and [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for system design notes.
