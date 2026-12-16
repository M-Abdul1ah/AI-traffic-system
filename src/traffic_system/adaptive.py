"""Rule-based adaptive traffic signal controller."""

from .models import Intersection


class AdaptiveSignalController:
    """Adjust green-light durations dynamically based on intersection queues.

    During a green phase, the controller holds green for at least ``min_green``
    seconds, then switches to yellow when the active directions clear while
    opposing vehicles are waiting, when the opposing queue exceeds the active
    queue, or when ``max_green`` is reached with opposing demand.
    """

    PHASES = (
        "north_south_green",
        "north_south_yellow",
        "east_west_green",
        "east_west_yellow",
    )

    def __init__(
        self,
        intersection: Intersection,
        min_green: int = 5,
        max_green: int = 45,
        yellow_duration: int = 5,
    ) -> None:
        if min_green <= 0:
            raise ValueError("min_green must be positive.")
        if max_green < min_green:
            raise ValueError("max_green must be at least min_green.")
        if yellow_duration <= 0:
            raise ValueError("yellow_duration must be positive.")

        self.intersection = intersection
        self.min_green = min_green
        self.max_green = max_green
        self.yellow_duration = yellow_duration

        self.phase_index = 0
        self.elapsed_in_phase = 0
        self.remaining_seconds = self.max_green

    @property
    def current_phase(self) -> str:
        return self.PHASES[self.phase_index]

    def advance_time(self, seconds: int = 1) -> None:
        if seconds <= 0:
            raise ValueError("Time must be positive.")

        for _ in range(seconds):
            self._step_one_second()

    def _step_one_second(self) -> None:
        self.elapsed_in_phase += 1
        phase = self.current_phase

        if phase.endswith("_yellow"):
            self.remaining_seconds -= 1
            if self.remaining_seconds <= 0:
                self._next_phase()
            return

        active_queue, opposing_queue = self._axis_queues(phase)
        self.remaining_seconds = max(0, self.max_green - self.elapsed_in_phase)

        if self.elapsed_in_phase < self.min_green:
            return

        should_switch = (
            opposing_queue > 0
            and (
                active_queue == 0
                or opposing_queue > active_queue
                or self.elapsed_in_phase >= self.max_green
            )
        )
        if should_switch:
            self._next_phase()

    def _next_phase(self) -> None:
        self.phase_index = (self.phase_index + 1) % len(self.PHASES)
        self.elapsed_in_phase = 0
        if self.current_phase.endswith("_yellow"):
            self.remaining_seconds = self.yellow_duration
        else:
            self.remaining_seconds = self.max_green

    def _axis_queues(self, phase: str) -> tuple[int, int]:
        ns_queue = (
            self.intersection.get_queue_count("north")
            + self.intersection.get_queue_count("south")
        )
        ew_queue = (
            self.intersection.get_queue_count("east")
            + self.intersection.get_queue_count("west")
        )
        if phase == "north_south_green":
            return ns_queue, ew_queue
        return ew_queue, ns_queue
