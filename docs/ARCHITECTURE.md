# AI Traffic System — Architecture

## 1. System Overview

AI Traffic System is a research project designed to simulate traffic intersections, monitor traffic conditions, and progressively develop intelligent traffic signal control.

The current system has two independent components:

- Frontend: React, TypeScript, and Vite.
- Backend: Python-based traffic simulation.

Frontend and backend integration is planned but not yet implemented.

## 2. High-Level Architecture

```text
              AI TRAFFIC SYSTEM
                      |
             +--------+--------+
             |                 |
          Frontend           Backend
             |                 |
       React + TS            Python
             |                 |
         Dashboard      +------+------+
                        |      |      |
                      Models Signals Metrics
                        \      |      /
                         Simulation
                              |
                       Traffic Results