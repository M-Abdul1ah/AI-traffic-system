import pytest

from traffic_system import (
    AdaptiveSignalController,
    DEFAULT_SCENARIOS,
    Intersection,
    TrafficScenario,
    TrafficSimulation,
    Vehicle,
    compare_controllers,
)


def test_adaptive_controller_validates_parameters():
    intersection = Intersection()
    with pytest.raises(ValueError):
        AdaptiveSignalController(intersection, min_green=0)
    with pytest.raises(ValueError):
        AdaptiveSignalController(intersection, min_green=10, max_green=5)
    with pytest.raises(ValueError):
        AdaptiveSignalController(intersection, yellow_duration=0)


def test_adaptive_controller_switches_early_when_active_empty_and_opposing_waiting():
    intersection = Intersection()
    intersection.add_vehicle("east", Vehicle("E-1"))
    intersection.add_vehicle("east", Vehicle("E-2"))

    controller = AdaptiveSignalController(
        intersection, min_green=5, max_green=30, yellow_duration=5
    )
    assert controller.current_phase == "north_south_green"

    controller.advance_time(4)
    assert controller.current_phase == "north_south_green"

    controller.advance_time(1)
    assert controller.current_phase == "north_south_yellow"

    controller.advance_time(5)
    assert controller.current_phase == "east_west_green"


def test_adaptive_controller_holds_green_when_opposing_empty():
    intersection = Intersection()
    intersection.add_vehicle("north", Vehicle("N-1"))

    controller = AdaptiveSignalController(
        intersection, min_green=5, max_green=10, yellow_duration=5
    )
    controller.advance_time(15)
    assert controller.current_phase == "north_south_green"


def test_adaptive_simulation_integration():
    intersection = Intersection()
    for i in range(10):
        intersection.add_vehicle("east", Vehicle(f"E-{i}"))

    controller = AdaptiveSignalController(intersection, min_green=5)
    sim = TrafficSimulation(intersection=intersection, signal_controller=controller)
    metrics = sim.run(20)

    assert metrics.get_throughput() == 10
    assert metrics.get_vehicle_count() == 0


def test_compare_controllers_improves_imbalanced_demand():
    scenario = DEFAULT_SCENARIOS["imbalanced_east_west"]
    results = compare_controllers(scenario)

    fixed = results["fixed_time"]
    adaptive = results["adaptive"]

    assert adaptive.throughput >= fixed.throughput
    assert adaptive.average_waiting_time < fixed.average_waiting_time


def test_all_default_scenarios_run_cleanly():
    for name, scenario in DEFAULT_SCENARIOS.items():
        results = compare_controllers(scenario)
        assert set(results.keys()) == {"fixed_time", "adaptive"}
        assert results["fixed_time"].scenario_name == name
        assert results["adaptive"].scenario_name == name
        assert results["adaptive"].max_queue_length >= 0


def test_scenario_validates_inputs():
    with pytest.raises(ValueError):
        TrafficScenario("bad", "bad", duration_seconds=0)
    with pytest.raises(ValueError):
        TrafficScenario("bad", "bad", duration_seconds=10, initial_queues={"up": 1})
