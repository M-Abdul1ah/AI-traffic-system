from traffic_system import Vehicle, Intersection


def test_traffic_system_package_imports():
    import traffic_system
    assert traffic_system is not None


def test_vehicle_creation():
    vehicle = Vehicle("CAR-001")
    assert vehicle.vehicle_id == "CAR-001"
    assert vehicle.waiting_time == 0


def test_add_vehicle_to_intersection():
    intersection = Intersection()
    vehicle = Vehicle("CAR-001")
    intersection.add_vehicle("north", vehicle)
    assert intersection.get_queue_count("north") == 1
    assert intersection.get_total_vehicles() == 1


def test_four_direction_queues():
    intersection = Intersection()
    for direction in ("north", "south", "east", "west"):
        intersection.add_vehicle(direction, Vehicle(direction))
    assert intersection.get_total_vehicles() == 4


def test_vehicle_waiting_time():
    intersection = Intersection()
    vehicle = Vehicle("CAR-001")
    intersection.add_vehicle("north", vehicle)
    intersection.advance_time(5)
    assert vehicle.waiting_time == 5

from traffic_system import SignalController


def test_signal_starts_with_north_south_green():
    signal = SignalController()
    assert signal.current_phase == "north_south_green"
    assert signal.remaining_seconds == 30


def test_signal_changes_to_yellow_after_30_seconds():
    signal = SignalController()
    signal.advance_time(30)
    assert signal.current_phase == "north_south_yellow"
    assert signal.remaining_seconds == 5


def test_signal_changes_to_east_west_green():
    signal = SignalController()
    signal.advance_time(35)
    assert signal.current_phase == "east_west_green"
    assert signal.remaining_seconds == 30


def test_signal_completes_full_cycle():
    signal = SignalController()
    signal.advance_time(70)
    assert signal.current_phase == "north_south_green"
    assert signal.remaining_seconds == 30


def test_signal_rejects_invalid_time():
    import pytest

    signal = SignalController()

    with pytest.raises(ValueError):
        signal.advance_time(0)

from traffic_system import TrafficMetrics


def test_metrics_vehicle_count():
    intersection = Intersection()
    intersection.add_vehicle("north", Vehicle("CAR-001"))
    intersection.add_vehicle("south", Vehicle("CAR-002"))

    metrics = TrafficMetrics(intersection)

    assert metrics.get_vehicle_count() == 2


def test_metrics_direction_counts():
    intersection = Intersection()
    intersection.add_vehicle("north", Vehicle("CAR-001"))
    intersection.add_vehicle("east", Vehicle("CAR-002"))

    metrics = TrafficMetrics(intersection)

    assert metrics.get_direction_counts() == {
        "north": 1,
        "south": 0,
        "east": 1,
        "west": 0,
    }


def test_metrics_average_waiting_time():
    intersection = Intersection()
    first = Vehicle("CAR-001")
    second = Vehicle("CAR-002")

    first.wait(10)
    second.wait(20)

    intersection.add_vehicle("north", first)
    intersection.add_vehicle("south", second)

    metrics = TrafficMetrics(intersection)

    assert metrics.get_average_waiting_time() == 15.0


def test_metrics_empty_average_waiting_time():
    metrics = TrafficMetrics(Intersection())

    assert metrics.get_average_waiting_time() == 0.0


def test_metrics_throughput():
    metrics = TrafficMetrics(Intersection())
    metrics.record_processed_vehicle()
    metrics.record_processed_vehicle(2)

    assert metrics.get_throughput() == 3


def test_metrics_reject_invalid_throughput():
    import pytest

    metrics = TrafficMetrics(Intersection())

    with pytest.raises(ValueError):
        metrics.record_processed_vehicle(0)

from traffic_system import TrafficSimulation


def test_simulation_processes_vehicles_on_green_signal():
    simulation = TrafficSimulation()

    simulation.intersection.add_vehicle("north", Vehicle("CAR-001"))
    simulation.intersection.add_vehicle("south", Vehicle("CAR-002"))
    simulation.intersection.add_vehicle("east", Vehicle("CAR-003"))

    simulation.step()

    assert simulation.metrics.get_throughput() == 2
    assert simulation.intersection.get_queue_count("north") == 0
    assert simulation.intersection.get_queue_count("south") == 0
    assert simulation.intersection.get_queue_count("east") == 1


def test_simulation_increases_waiting_time():
    simulation = TrafficSimulation()

    vehicle = Vehicle("CAR-001")
    simulation.intersection.add_vehicle("east", vehicle)

    simulation.step()

    assert vehicle.waiting_time == 1


def test_simulation_advances_signal():
    simulation = TrafficSimulation()

    simulation.step(30)

    assert simulation.signal_controller.current_phase == "north_south_yellow"


def test_simulation_rejects_invalid_time():
    import pytest

    simulation = TrafficSimulation()

    with pytest.raises(ValueError):
        simulation.step(0)
