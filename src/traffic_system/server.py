"""Lightweight HTTP API server for the AI Traffic System dashboard."""

from dataclasses import asdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import threading
from typing import Any
from urllib.parse import parse_qs, urlparse

from .adaptive import AdaptiveSignalController
from .models import DIRECTIONS, Intersection, Vehicle
from .scenarios import DEFAULT_SCENARIOS, compare_controllers
from .signals import SignalController
from .simulation import TrafficSimulation


class SimulationSession:
    """Thread-safe live simulation session controlled over HTTP."""

    def __init__(
        self,
        mode: str = "adaptive",
        scenario_name: str = "imbalanced_east_west",
    ) -> None:
        self._lock = threading.Lock()
        self.mode = mode
        self.scenario_name = scenario_name
        self.elapsed_seconds = 0
        self._vehicle_seq = 0
        self.simulation = self._build_simulation(mode, scenario_name)

    def _build_simulation(
        self, mode: str, scenario_name: str
    ) -> TrafficSimulation:
        if mode not in ("fixed_time", "adaptive"):
            raise ValueError(f"Unsupported controller mode: {mode}")
        if scenario_name not in DEFAULT_SCENARIOS:
            raise ValueError(f"Unknown scenario: {scenario_name}")

        intersection = Intersection()
        scenario = DEFAULT_SCENARIOS[scenario_name]
        for direction, count in scenario.initial_queues.items():
            for _ in range(count):
                self._vehicle_seq += 1
                intersection.add_vehicle(
                    direction, Vehicle(f"{direction}-{self._vehicle_seq}")
                )

        controller: Any = (
            AdaptiveSignalController(intersection)
            if mode == "adaptive"
            else SignalController()
        )
        return TrafficSimulation(
            intersection=intersection,
            signal_controller=controller,
        )

    def reset(
        self,
        mode: str | None = None,
        scenario_name: str | None = None,
    ) -> dict[str, Any]:
        with self._lock:
            next_mode = mode or self.mode
            next_scenario = scenario_name or self.scenario_name
            self._vehicle_seq = 0
            self.elapsed_seconds = 0
            self.simulation = self._build_simulation(next_mode, next_scenario)
            self.mode = next_mode
            self.scenario_name = next_scenario
            return self._snapshot()

    def step(self, seconds: int = 1) -> dict[str, Any]:
        if seconds <= 0:
            raise ValueError("seconds must be positive.")
        with self._lock:
            scenario = DEFAULT_SCENARIOS[self.scenario_name]
            for _ in range(seconds):
                self.elapsed_seconds += 1
                for direction, interval in scenario.arrival_intervals.items():
                    if self.elapsed_seconds % interval == 0:
                        self._vehicle_seq += 1
                        self.simulation.intersection.add_vehicle(
                            direction,
                            Vehicle(f"{direction}-{self._vehicle_seq}"),
                        )
                self.simulation.step(1)
            return self._snapshot()

    def add_vehicles(self, direction: str, count: int = 1) -> dict[str, Any]:
        if direction not in DIRECTIONS:
            raise ValueError(f"Invalid direction: {direction}")
        if count <= 0:
            raise ValueError("count must be positive.")
        with self._lock:
            for _ in range(count):
                self._vehicle_seq += 1
                self.simulation.intersection.add_vehicle(
                    direction, Vehicle(f"{direction}-{self._vehicle_seq}")
                )
            return self._snapshot()

    def get_state(self) -> dict[str, Any]:
        with self._lock:
            return self._snapshot()

    def _snapshot(self) -> dict[str, Any]:
        metrics = self.simulation.metrics
        controller = self.simulation.signal_controller
        return {
            "mode": self.mode,
            "scenario": self.scenario_name,
            "available_scenarios": list(DEFAULT_SCENARIOS.keys()),
            "elapsed_seconds": self.elapsed_seconds,
            "phase": controller.current_phase,
            "remaining_seconds": controller.remaining_seconds,
            "direction_counts": metrics.get_direction_counts(),
            "total_waiting": metrics.get_vehicle_count(),
            "throughput": metrics.get_throughput(),
            "average_waiting_time": round(
                metrics.get_average_waiting_time(), 2
            ),
        }


def make_handler(session: SimulationSession) -> type[BaseHTTPRequestHandler]:
    """Create an HTTP request handler bound to a SimulationSession."""

    class TrafficAPIHandler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            return

        def _send_json(self, status: int, payload: dict[str, Any]) -> None:
            body = json.dumps(payload).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header(
                "Access-Control-Allow-Methods", "GET, POST, OPTIONS"
            )
            self.send_header("Access-Control-Allow-Headers", "Content-Type")
            self.end_headers()
            self.wfile.write(body)

        def _read_json(self) -> dict[str, Any]:
            length = int(self.headers.get("Content-Length", "0"))
            if length == 0:
                return {}
            raw = self.rfile.read(length).decode("utf-8")
            data = json.loads(raw)
            if not isinstance(data, dict):
                raise ValueError("JSON body must be an object.")
            return data

        def do_OPTIONS(self) -> None:  # noqa: N802
            self._send_json(200, {"status": "ok"})

        def do_GET(self) -> None:  # noqa: N802
            parsed = urlparse(self.path)
            if parsed.path == "/api/health":
                self._send_json(200, {"status": "ok"})
            elif parsed.path == "/api/state":
                self._send_json(200, session.get_state())
            elif parsed.path == "/api/compare":
                query = parse_qs(parsed.query)
                scenario_name = query.get(
                    "scenario", [session.scenario_name]
                )[0]
                if scenario_name not in DEFAULT_SCENARIOS:
                    self._send_json(
                        400, {"error": f"Unknown scenario: {scenario_name}"}
                    )
                    return
                results = compare_controllers(DEFAULT_SCENARIOS[scenario_name])
                self._send_json(
                    200,
                    {
                        "scenario": scenario_name,
                        "results": {
                            name: asdict(result)
                            for name, result in results.items()
                        },
                    },
                )
            else:
                self._send_json(404, {"error": "Not found"})

        def do_POST(self) -> None:  # noqa: N802
            parsed = urlparse(self.path)
            try:
                body = self._read_json()
                if parsed.path == "/api/step":
                    seconds = int(body.get("seconds", 1))
                    self._send_json(200, session.step(seconds))
                elif parsed.path == "/api/reset":
                    mode = body.get("mode")
                    scenario = body.get("scenario")
                    self._send_json(200, session.reset(mode, scenario))
                elif parsed.path == "/api/vehicles":
                    direction = str(body.get("direction", ""))
                    count = int(body.get("count", 1))
                    self._send_json(
                        200, session.add_vehicles(direction, count)
                    )
                else:
                    self._send_json(404, {"error": "Not found"})
            except (ValueError, json.JSONDecodeError) as exc:
                self._send_json(400, {"error": str(exc)})

    return TrafficAPIHandler


def create_server(
    host: str = "127.0.0.1",
    port: int = 8000,
    session: SimulationSession | None = None,
) -> ThreadingHTTPServer:
    """Create a configured ThreadingHTTPServer for the Traffic API."""
    active_session = session or SimulationSession()
    return ThreadingHTTPServer((host, port), make_handler(active_session))


def main() -> None:
    server = create_server()
    host, port = server.server_address
    print(f"AI Traffic System API running at http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down server.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
