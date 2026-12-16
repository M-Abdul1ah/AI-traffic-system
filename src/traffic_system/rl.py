"""Lightweight tabular Q-learning traffic signal controller (V4)."""

from collections import defaultdict
import random

from .models import Intersection


def _bucket_queue(count: int) -> int:
    if count == 0:
        return 0
    if count <= 5:
        return 1
    if count <= 15:
        return 2
    return 3


class QLearningSignalController:
    """Reinforcement-learning signal controller using tabular Q-learning.

    State: (phase_index, ns_queue_bucket, ew_queue_bucket)
    Action: 0 = keep current green phase, 1 = switch to yellow transition.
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
        alpha: float = 0.15,
        gamma: float = 0.9,
        epsilon: float = 0.1,
        seed: int = 42,
        q_table: dict[tuple[int, int, int], list[float]] | None = None,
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
        self.alpha = alpha
        self.gamma = gamma
        self.epsilon = epsilon
        self._rng = random.Random(seed)
        self.q_table: dict[tuple[int, int, int], list[float]] = (
            q_table
            if q_table is not None
            else defaultdict(lambda: [0.0, 0.0])
        )

        self.phase_index = 0
        self.elapsed_in_phase = 0
        self.remaining_seconds = self.max_green
        self._last_state: tuple[int, int, int] | None = None
        self._last_action: int | None = None

    @property
    def current_phase(self) -> str:
        return self.PHASES[self.phase_index]

    def _state(self) -> tuple[int, int, int]:
        ns = (
            self.intersection.get_queue_count("north")
            + self.intersection.get_queue_count("south")
        )
        ew = (
            self.intersection.get_queue_count("east")
            + self.intersection.get_queue_count("west")
        )
        return (self.phase_index, _bucket_queue(ns), _bucket_queue(ew))

    def _reward(self) -> float:
        # Penalize total waiting vehicles to encourage clearing queues quickly.
        return -float(self.intersection.get_total_vehicles())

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

        self.remaining_seconds = max(0, self.max_green - self.elapsed_in_phase)
        if self.elapsed_in_phase < self.min_green:
            return

        state = self._state()
        if self._last_state is not None and self._last_action is not None:
            reward = self._reward()
            old_q = self.q_table[self._last_state][self._last_action]
            next_max = max(self.q_table[state])
            self.q_table[self._last_state][self._last_action] = old_q + self.alpha * (
                reward + self.gamma * next_max - old_q
            )

        if self.elapsed_in_phase >= self.max_green:
            action = 1
        elif self._rng.random() < self.epsilon:
            action = self._rng.choice([0, 1])
        else:
            q_vals = self.q_table[state]
            action = 0 if q_vals[0] >= q_vals[1] else 1

        self._last_state = state
        self._last_action = action

        if action == 1:
            self._next_phase()

    def _next_phase(self) -> None:
        self.phase_index = (self.phase_index + 1) % len(self.PHASES)
        self.elapsed_in_phase = 0
        if self.current_phase.endswith("_yellow"):
            self.remaining_seconds = self.yellow_duration
        else:
            self.remaining_seconds = self.max_green
