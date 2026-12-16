"""Multi-intersection arterial corridor with emergency green-corridor priority."""

from dataclasses import dataclass
from typing import Any

from .adaptive import AdaptiveSignalController
from .models import DIRECTIONS, Intersection, Vehicle
from .simulation import TrafficSimulation


@dataclass(frozen=True)
class JunctionSnapshot:
    """State snapshot for one intersection in a corridor."""

    junction_id: str
    name: str
    phase: str
    remaining_seconds: int
    direction_counts: dict[str, int]
    total_waiting: int
    throughput: int
    average_waiting_time: float


class CorridorSimulation:
    """Manage a sequence of connected intersections with emergency priority."""

    def __init__(self, num_junctions: int = 3) -> None:
        if num_junctions <= 0:
            raise ValueError("num_junctions must be positive.")

        self.num_junctions = num_junctions
        self.elapsed_seconds = 0
        self.emergency_active = False
        self.emergency_axis: str | None = None
        self._vehicle_seq = 0

        self.junctions: list[TrafficSimulation] = []
        for idx in range(num_junctions):
            intersection = Intersection()
            # Seed varied initial demand across the corridor.
            for direction, count in (
                ("north", 3 + idx),
                ("south", 2 + idx),
                ("east", 8 + idx * 2),
                ("west", 6 + idx),
            ):
                for _ in range(count):
                    self._vehicle_seq += 1
                    intersection.add_vehicle(
                        direction, Vehicle(f"J{idx + 1}-{direction}-{self._vehicle_seq}")
                    )
            controller = AdaptiveSignalController(intersection)
            self.junctions.append(
                TrafficSimulation(
                    intersection=intersection,
                    signal_controller=controller,
                )
            )

    def trigger_emergency(self, axis: str = "east_west") -> None:
        """Activate green-corridor priority along an axis ('east_west' or 'north_south')."""
        if axis not in ("east_west", "north_south"):
            raise ValueError("axis must be 'east_west' or 'north_south'.")
        self.emergency_active = True
        self.emergency_axis = axis

        target_phase = (
            "east_west_green" if axis == "east_west" else "north_south_green"
        )
        for sim in self.junctions:
            controller = sim.signal_controller
            target_index = controller.PHASES.index(target_phase)
            controller.phase_index = target_index
            controller.elapsed_in_phase = 0
            controller.remaining_seconds = controller.max_green

    def clear_emergency(self) -> None:
        """Deactivate emergency override and resume normal adaptive control."""
        self.emergency_active = False
        self.emergency_axis = None

    def step(self, seconds: int = 1) -> None:
        if seconds <= 0:
            raise ValueError("seconds must be positive.")

        for _ in range(seconds):
            self.elapsed_seconds += 1
            for idx, sim in enumerate(self.junctions):
                if self.elapsed_seconds % 3 == 0:
                    for direction in ("east", "west"):
                        self._vehicle_seq += 1
                        sim.intersection.add_vehicle(
                            direction,
                            Vehicle(f"J{idx + 1}-{direction}-{self._vehicle_seq}"),
                        )
                if self.elapsed_seconds % 6 == 0:
                    for direction in ("north", "south"):
                        self._vehicle_seq += 1
                        sim.intersection.add_vehicle(
                            direction,
                            Vehicle(f"J{idx + 1}-{direction}-{self._vehicle_seq}"),
                        )

                if self.emergency_active and self.emergency_axis is not None:
                    self._step_emergency_junction(sim, self.emergency_axis)
                else:
                    sim.step(1)

    @staticmethod
    def _step_emergency_junction(sim: TrafficSimulation, axis: str) -> None:
        active_directions = (
            ("east", "west") if axis == "east_west" else ("north", "south")
        )
        # Emergency green corridor clears up to 2 vehicles/sec per active direction.
        for direction in active_directions:
            queue = sim.intersection.queues[direction]
            for _ in range(2):
                if queue:
                    queue.pop(0)
                    sim.metrics.record_processed_vehicle()
        sim.intersection.advance_time(1)

    def get_snapshot(self) -> dict[str, Any]:
        junction_snapshots = []
        total_throughput = 0
        total_waiting = 0

        for idx, sim in enumerate(self.junctions):
            waiting = sim.metrics.get_vehicle_count()
            throughput = sim.metrics.get_throughput()
            total_waiting += waiting
            total_throughput += throughput
            junction_snapshots.append(
                {
                    "junction_id": f"J{idx + 1}",
                    "name": f"Junction {idx + 1}",
                    "phase": sim.signal_controller.current_phase,
                    "remaining_seconds": sim.signal_controller.remaining_seconds,
                    "direction_counts": sim.metrics.get_direction_counts(),
                    "total_waiting": waiting,
                    "throughput": throughput,
                    "average_waiting_time": round(
                        sim.metrics.get_average_waiting_time(), 2
                    ),
                }
            )

        return {
            "elapsed_seconds": self.elapsed_seconds,
            "emergency_active": self.emergency_active,
            "emergency_axis": self.emergency_axis,
            "total_waiting": total_waiting,
            "total_throughput": total_throughput,
            "junctions": junction_snapshots,
        }
