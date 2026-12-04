from .models import Intersection
from .signals import SignalController
from .metrics import TrafficMetrics


class TrafficSimulation:
    def __init__(self):
        self.intersection = Intersection()
        self.signal_controller = SignalController()
        self.metrics = TrafficMetrics(self.intersection)

    def step(self, seconds: int = 1) -> None:
        if seconds <= 0:
            raise ValueError("Simulation time must be positive.")

        for _ in range(seconds):
            phase = self.signal_controller.current_phase

            if phase == "north_south_green":
                active_directions = ("north", "south")
            elif phase == "east_west_green":
                active_directions = ("east", "west")
            else:
                active_directions = ()

            for direction in active_directions:
                queue = self.intersection.queues[direction]

                if queue:
                    queue.pop(0)
                    self.metrics.record_processed_vehicle()

            self.intersection.advance_time(1)
            self.signal_controller.advance_time(1)

    def run(self, seconds: int) -> TrafficMetrics:
        self.step(seconds)
        return self.metrics
