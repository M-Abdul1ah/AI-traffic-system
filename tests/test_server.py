import json
import threading
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pytest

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
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)
