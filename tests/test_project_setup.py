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
