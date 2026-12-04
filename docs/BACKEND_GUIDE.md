# Backend Guide

## 1. Overview

The backend is a Python-based traffic simulation engine. It models vehicles, intersection queues, traffic signals, and basic performance metrics.

## 2. Project Modules

### models.py

Defines the core traffic objects.

- `Vehicle`: Represents an individual vehicle.
- `Intersection`: Maintains vehicle queues for north, south, east, and west.

### signals.py

Defines the `SignalController`.

The controller uses four fixed-time phases:

| Phase | Duration |
|---|---:|
| North-South Green | 30 seconds |
| North-South Yellow | 5 seconds |
| East-West Green | 30 seconds |
| East-West Yellow | 5 seconds |

### metrics.py

Defines `TrafficMetrics`.

It tracks:
- Total vehicles waiting.
- Vehicles waiting in each direction.
- Average waiting time.
- Cumulative processed vehicles (throughput counter).

### simulation.py

Defines `TrafficSimulation`.

It connects the intersection, signal controller, and metrics into one simulation.

## 3. Simulation Behavior

During each simulated second:

1. The current signal phase is checked.
2. During green, one vehicle per active direction can be processed.
3. Yellow phases do not process vehicles.
4. Remaining vehicles accumulate waiting time.
5. The signal controller advances.

## 4. Important Limitations

The current model is a basic research prototype.

- It does not model turning movements.
- It does not model individual lanes.
- It does not include pedestrian crossings.
- It does not perform real-time vehicle detection.
- It uses fixed-time signals rather than AI-based adaptive control.

## 5. Future Improvements

- Add realistic vehicle arrival patterns.
- Introduce lane and turning models.
- Integrate vehicle detection.
- Develop adaptive signal control.
- Compare adaptive control against the fixed-time baseline.