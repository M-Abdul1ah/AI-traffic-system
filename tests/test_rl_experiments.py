import pytest

from traffic_system import (
    DEFAULT_SCENARIOS,
    Intersection,
    QLearningSignalController,
    run_all_experiments,
    run_benchmark_experiment,
    train_q_learning,
)


def test_q_learning_controller_validates_parameters():
    intersection = Intersection()
    with pytest.raises(ValueError):
        QLearningSignalController(intersection, min_green=0)
    with pytest.raises(ValueError):
        QLearningSignalController(intersection, min_green=10, max_green=5)
    with pytest.raises(ValueError):
        QLearningSignalController(intersection, yellow_duration=0)


def test_q_learning_training_is_reproducible():
    scenario = DEFAULT_SCENARIOS["imbalanced_east_west"]
    q1 = train_q_learning(scenario, episodes=10, seed=7)
    q2 = train_q_learning(scenario, episodes=10, seed=7)

    assert len(q1) > 0
    assert dict(q1) == dict(q2)


def test_benchmark_experiment_returns_all_three_controllers():
    scenario = DEFAULT_SCENARIOS["imbalanced_east_west"]
    results = run_benchmark_experiment(scenario, episodes=15, seed=42)

    assert set(results.keys()) == {"fixed_time", "adaptive", "q_learning"}
    assert results["q_learning"].throughput > 0
    assert results["q_learning"].average_waiting_time < results["fixed_time"].average_waiting_time


def test_run_all_experiments_covers_default_scenarios():
    all_results = run_all_experiments(episodes=10)
    assert set(all_results.keys()) == set(DEFAULT_SCENARIOS.keys())
