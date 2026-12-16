import base64
import json
import threading
from types import SimpleNamespace
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pytest

from traffic_system.detection import VehicleDetector
from traffic_system.server import SimulationSession, create_server


def _request_json(url: str, method: str = "GET", payload: dict | None = None):
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = Request(
        url,
        data=data,
        method=method,
        headers={"Content-Type": "application/json"},
    )
    with urlopen(req) as resp:
        return resp.status, json.loads(resp.read().decode("utf-8"))


def test_simulation_session_lifecycle():
    session = SimulationSession(mode="adaptive", scenario_name="balanced_low")
    initial = session.get_state()
    assert initial["mode"] == "adaptive"
    assert initial["total_waiting"] == 16

    stepped = session.step(5)
    assert stepped["elapsed_seconds"] == 5
    assert stepped["throughput"] > 0

    added = session.add_vehicles("north", 3)
    assert added["direction_counts"]["north"] >= 3

    reset = session.reset(mode="fixed_time", scenario_name="imbalanced_east_west")
    assert reset["mode"] == "fixed_time"
    assert reset["scenario"] == "imbalanced_east_west"
    assert reset["elapsed_seconds"] == 0


def test_http_server_endpoints():
    server = create_server(host="127.0.0.1", port=0)
    host, port = server.server_address
    base = f"http://{host}:{port}"
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    try:
        status, health = _request_json(f"{base}/api/health")
        assert status == 200
        assert health == {"status": "ok"}

        status, state = _request_json(f"{base}/api/state")
        assert status == 200
        assert state["phase"] == "north_south_green"

        status, stepped = _request_json(
            f"{base}/api/step", method="POST", payload={"seconds": 2}
        )
        assert status == 200
        assert stepped["elapsed_seconds"] == 2

        status, added = _request_json(
            f"{base}/api/vehicles",
            method="POST",
            payload={"direction": "east", "count": 4},
        )
        assert status == 200
        assert added["total_waiting"] >= 4

        status, compared = _request_json(
            f"{base}/api/compare?scenario=imbalanced_east_west"
        )
        assert status == 200
        assert set(compared["results"].keys()) == {"fixed_time", "adaptive"}

        status, reset = _request_json(
            f"{base}/api/reset",
            method="POST",
            payload={"mode": "fixed_time", "scenario": "balanced_low"},
        )
        assert status == 200
        assert reset["mode"] == "fixed_time"
        assert reset["elapsed_seconds"] == 0

        with pytest.raises(HTTPError) as exc:
            _request_json(
                f"{base}/api/vehicles",
                method="POST",
                payload={"direction": "invalid", "count": 1},
            )
        assert exc.value.code == 400

        status, corridor = _request_json(f"{base}/api/corridor")
        assert status == 200
        assert len(corridor["junctions"]) == 3

        status, corridor_emerg = _request_json(
            f"{base}/api/corridor/emergency",
            method="POST",
            payload={"active": True, "axis": "east_west"},
        )
        assert status == 200
        assert corridor_emerg["emergency_active"] is True

        status, corridor_stepped = _request_json(
            f"{base}/api/corridor/step",
            method="POST",
            payload={"seconds": 2},
        )
        assert status == 200
        assert corridor_stepped["elapsed_seconds"] == 2

        status, corridor_reset = _request_json(
            f"{base}/api/corridor/reset",
            method="POST",
            payload={},
        )
        assert status == 200
        assert corridor_reset["emergency_active"] is False

        status, detected = _request_json(
            f"{base}/api/detect",
            method="POST",
            payload={
                "vehicle_count": 18,
                "direction": "east",
                "apply_to_simulation": True,
            },
        )
        assert status == 200
        assert detected["density"] == "high"
        assert detected["recommended_green_seconds"] == 45
        assert detected["applied_to_simulation"] is True
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_detection_endpoint_with_injected_detector():
    fake_model = SimpleNamespace(
        predict=lambda **kwargs: [
            SimpleNamespace(
                boxes=[
                    SimpleNamespace(cls=[2], conf=[0.92], xyxy=[[0, 0, 10, 10]]),
                    SimpleNamespace(cls=[7], conf=[0.85], xyxy=[[5, 5, 20, 20]]),
                ]
            )
        ]
    )
    session = SimulationSession(detector=VehicleDetector(model=fake_model))
    b64 = base64.b64encode(b"fake-image-bytes").decode("ascii")
    result = session.analyze_detection(
        image_base64=b64, direction="north", apply_to_simulation=False
    )
    assert result["vehicle_count"] == 2
    assert result["detector_backend"] == "yolo"
    assert result["class_counts"] == {"car": 1, "truck": 1}
    assert result["density"] == "low"
    assert result["recommended_green_seconds"] == 15
