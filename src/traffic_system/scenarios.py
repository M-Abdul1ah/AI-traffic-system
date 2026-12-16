"""Traffic-demand scenarios and controller comparison utilities."""

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from .adaptive import AdaptiveSignalController
from .models import DIRECTIONS, Intersection, Vehicle
from .signals import SignalController
from .simulation import TrafficSimulation


@dataclass(frozen=True)
class TrafficScenario:
    """Deterministic traffic-demand scenario for evaluating controllers."""

    name: str
    description: str
    duration_seconds: int
    initial_queues: dict[str, int] = field(default_factory=dict)
    arrival_intervals: dict[str, int] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.duration_seconds <= 0:
            raise ValueError("duration_seconds must be positive.")
        for direction, count in self.initial_queues.items():
            if direction not in DIRECTIONS:
                raise ValueError(f"Invalid direction: {direction}")
            if count < 0:
                raise ValueError("Initial queue count cannot be negative.")
        for direction, interval in self.arrival_intervals.items():
            if direction not in DIRECTIONS:
                raise ValueError(f"Invalid direction: {direction}")
            if interval <= 0:
                raise ValueError("Arrival interval must be positive.")


@dataclass(frozen=True)
class SimulationResult:
    """Performance metrics collected from running one scenario."""

    controller_name: str
    scenario_name: str
    throughput: int
    remaining_vehicles: int
    average_waiting_time: float
    max_queue_length: int
    direction_counts: dict[str, int]


DEFAULT_SCENARIOS: dict[str, TrafficScenario] = {
    "balanced_low": TrafficScenario(
        name="balanced_low",
        description="Steady light demand across all four directions.",
        duration_seconds=120,
        initial_queues={"north": 4, "south": 4, "east": 4, "west": 4},
        arrival_intervals={"north": 6, "south": 6, "east": 6, "west": 6},
    ),
    "imbalanced_east_west": TrafficScenario(
        name="imbalanced_east_west",
        description="Heavy east-west rush hour with light north-south traffic.",
        duration_seconds=120,
        initial_queues={"north": 2, "south": 2, "east": 20, "west": 20},
        arrival_intervals={"north": 15, "south": 15, "east": 2, "west": 2},
    ),
    "north_south_surge": TrafficScenario(
        name="north_south_surge",
        description="Heavy initial north-south queue with moderate east-west arrivals.",
        duration_seconds=120,
        initial_queues={"north": 25, "south": 25, "east": 5, "west": 5},
        arrival_intervals={"north": 3, "south": 3, "east": 8, "west": 8},
    ),
}


def run_scenario(
    scenario: TrafficScenario,
    controller_factory: Callable[[Intersection], Any],
    controller_name: str,
) -> SimulationResult:
    """Run a deterministic traffic scenario with the given signal controller."""
    intersection = Intersection()
    vehicle_seq = 0

    for direction, count in scenario.initial_queues.items():
        for _ in range(count):
            vehicle_seq += 1
            intersection.add_vehicle(
                direction, Vehicle(f"{direction}-{vehicle_seq}")
            )

    controller = controller_factory(intersection)
    sim = TrafficSimulation(
        intersection=intersection,
        signal_controller=controller,
    )

    max_queue_length = max(
        (intersection.get_queue_count(d) for d in DIRECTIONS), default=0
    )

    for second in range(1, scenario.duration_seconds + 1):
        for direction, interval in scenario.arrival_intervals.items():
            if second % interval == 0:
                vehicle_seq += 1
                intersection.add_vehicle(
                    direction, Vehicle(f"{direction}-{vehicle_seq}")
                )

        sim.step(1)
        current_max = max(
            intersection.get_queue_count(d) for d in DIRECTIONS
        )
        if current_max > max_queue_length:
            max_queue_length = current_max

    return SimulationResult(
        controller_name=controller_name,
        scenario_name=scenario.name,
        throughput=sim.metrics.get_throughput(),
        remaining_vehicles=sim.metrics.get_vehicle_count(),
        average_waiting_time=sim.metrics.get_average_waiting_time(),
        max_queue_length=max_queue_length,
        direction_counts=sim.metrics.get_direction_counts(),
    )


def compare_controllers(scenario: TrafficScenario) -> dict[str, SimulationResult]:
    """Compare the fixed-time baseline against the adaptive signal controller."""
    fixed_result = run_scenario(
        scenario,
        lambda _intersection: SignalController(),
        controller_name="fixed_time",
    )
    adaptive_result = run_scenario(
        scenario,
        lambda intersection: AdaptiveSignalController(intersection),
        controller_name="adaptive",
    )
    return {
        "fixed_time": fixed_result,
        "adaptive": adaptive_result,
    }
