from .models import Intersection


class TrafficMetrics:
    def __init__(self, intersection: Intersection):
        self.intersection = intersection
        self.processed_vehicles = 0

    def get_vehicle_count(self) -> int:
        return self.intersection.get_total_vehicles()

    def get_direction_counts(self) -> dict[str, int]:
        return {
            direction: self.intersection.get_queue_count(direction)
            for direction in self.intersection.queues
        }

    def get_average_waiting_time(self) -> float:
        vehicles = [
            vehicle
            for queue in self.intersection.queues.values()
            for vehicle in queue
        ]

        if not vehicles:
            return 0.0

        total_waiting_time = sum(
            vehicle.waiting_time for vehicle in vehicles
        )

        return total_waiting_time / len(vehicles)

    def record_processed_vehicle(self, count: int = 1) -> None:
        if count <= 0:
            raise ValueError("Processed vehicle count must be positive.")

        self.processed_vehicles += count

    def get_throughput(self) -> int:
        return self.processed_vehicles
