"""Reproducible V4 experiments comparing Fixed-Time, Adaptive, and Q-Learning RL."""

from collections import defaultdict

from .adaptive import AdaptiveSignalController
from .rl import QLearningSignalController
from .scenarios import (
    DEFAULT_SCENARIOS,
    SimulationResult,
    TrafficScenario,
    run_scenario,
)
from .signals import SignalController


def train_q_learning(
    scenario: TrafficScenario,
    episodes: int = 25,
    seed: int = 42,
) -> dict[tuple[int, int, int], list[float]]:
    """Train a shared Q-table over multiple deterministic episodes."""
    if episodes <= 0:
        raise ValueError("episodes must be positive.")

    q_table: dict[tuple[int, int, int], list[float]] = defaultdict(
        lambda: [0.0, 0.0]
    )
    for episode in range(episodes):
        epsilon = max(0.02, 0.3 * (1.0 - episode / episodes))
        run_scenario(
            scenario,
            lambda intersection, eps=epsilon, ep=episode: QLearningSignalController(
                intersection,
                epsilon=eps,
                seed=seed + ep,
                q_table=q_table,
            ),
            controller_name="q_learning_train",
        )
    return q_table


def run_benchmark_experiment(
    scenario: TrafficScenario,
    episodes: int = 25,
    seed: int = 42,
) -> dict[str, SimulationResult]:
    """Train Q-learning and compare Fixed-Time, Adaptive, and RL controllers."""
    trained_q = train_q_learning(scenario, episodes=episodes, seed=seed)

    fixed = run_scenario(
        scenario,
        lambda _intersection: SignalController(),
        controller_name="fixed_time",
    )
    adaptive = run_scenario(
        scenario,
        lambda intersection: AdaptiveSignalController(intersection),
        controller_name="adaptive",
    )
    q_learning = run_scenario(
        scenario,
        lambda intersection: QLearningSignalController(
            intersection,
            epsilon=0.0,
            alpha=0.0,
            seed=seed,
            q_table=trained_q,
        ),
        controller_name="q_learning",
    )
    return {
        "fixed_time": fixed,
        "adaptive": adaptive,
        "q_learning": q_learning,
    }


def run_all_experiments(
    episodes: int = 25,
) -> dict[str, dict[str, SimulationResult]]:
    """Run the 3-way benchmark across all default scenarios."""
    return {
        name: run_benchmark_experiment(scenario, episodes=episodes)
        for name, scenario in DEFAULT_SCENARIOS.items()
    }
