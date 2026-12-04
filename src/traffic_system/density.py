"""Simple frame-count-based traffic density estimation."""

from dataclasses import dataclass
from enum import Enum


class TrafficDensity(str, Enum):
    LOW = "low"
    MODERATE = "moderate"
    HIGH = "high"


@dataclass(frozen=True)
class DensityEstimator:
    """Classify traffic from the number of detected vehicles in one frame.

    These are configurable prototype thresholds, not calibrated road-capacity
    measurements. A later research stage can replace them with lane/area-aware
    density estimation.
    """

    low_max: int = 5
    moderate_max: int = 15

    def __post_init__(self) -> None:
        if self.low_max < 0:
            raise ValueError("low_max must be non-negative.")
        if self.moderate_max <= self.low_max:
            raise ValueError("moderate_max must be greater than low_max.")

    def estimate(self, vehicle_count: int) -> TrafficDensity:
        if vehicle_count < 0:
            raise ValueError("vehicle_count must be non-negative.")
        if vehicle_count <= self.low_max:
            return TrafficDensity.LOW
        if vehicle_count <= self.moderate_max:
            return TrafficDensity.MODERATE
        return TrafficDensity.HIGH
