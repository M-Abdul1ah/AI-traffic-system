from dataclasses import dataclass

DIRECTIONS = ("north", "south", "east", "west")


@dataclass
class Vehicle:
    vehicle_id: str
    waiting_time: int = 0

    def wait(self, seconds: int = 1) -> None:
        if seconds <= 0:
            raise ValueError("Waiting time must be positive.")
        self.waiting_time += seconds


class Intersection:
    def __init__(self):
        self.queues: dict[str, list[Vehicle]] = {
            direction: [] for direction in DIRECTIONS
        }

    def add_vehicle(self, direction: str, vehicle: Vehicle) -> None:
        if direction not in DIRECTIONS:
            raise ValueError(f"Invalid direction: {direction}")
        self.queues[direction].append(vehicle)

    def get_queue_count(self, direction: str) -> int:
        if direction not in DIRECTIONS:
            raise ValueError(f"Invalid direction: {direction}")
        return len(self.queues[direction])

    def get_total_vehicles(self) -> int:
        return sum(len(queue) for queue in self.queues.values())

    def advance_time(self, seconds: int = 1) -> None:
        if seconds <= 0:
            raise ValueError("Time must be positive.")
        for queue in self.queues.values():
            for vehicle in queue:
                vehicle.wait(seconds)
