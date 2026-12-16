import pytest

from traffic_system import CorridorSimulation


def test_corridor_validates_junction_count():
    with pytest.raises(ValueError):
        CorridorSimulation(num_junctions=0)


def test_corridor_emergency_green_wave_clears_axis_and_restores():
    corridor = CorridorSimulation(num_junctions=3)
    initial_snap = corridor.get_snapshot()
    assert len(initial_snap["junctions"]) == 3
    assert initial_snap["emergency_active"] is False

    corridor.trigger_emergency(axis="east_west")
    snap = corridor.get_snapshot()
    assert snap["emergency_active"] is True
    assert snap["emergency_axis"] == "east_west"
    assert all(j["phase"] == "east_west_green" for j in snap["junctions"])

    corridor.step(5)
    after_step = corridor.get_snapshot()
    assert after_step["total_throughput"] > 0

    corridor.clear_emergency()
    assert corridor.get_snapshot()["emergency_active"] is False


def test_corridor_rejects_invalid_emergency_axis():
    corridor = CorridorSimulation(num_junctions=2)
    with pytest.raises(ValueError):
        corridor.trigger_emergency(axis="diagonal")
