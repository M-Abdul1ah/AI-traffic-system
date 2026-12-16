# AI Traffic System

An AI-powered traffic management system designed to simulate intersections, detect vehicles, compare adaptive vs. fixed-time signal control, and monitor live traffic state in a web dashboard.

## Features

- **4-Way Traffic Simulation (`src/traffic_system/`):** Vehicle queues, fixed-time & adaptive signal controllers, performance metrics, and demand scenarios.
- **AI Vehicle Detection:** Optional YOLO-based vehicle detection and frame/video density estimation (`ultralytics`, `opencv-python`).
- **Live Monitoring Dashboard (`frontend/`):** React + TypeScript UI connected to the Python simulation API.

## Quick Start

### 1. Run Python Tests
```bash
.venv\Scripts\python.exe -m pytest -v
```

### 2. Start Backend API Server
```bash
.venv\Scripts\python.exe -m traffic_system.server
```

### 3. Start Frontend Dashboard
```bash
cd frontend
npm install
npm run dev
```
