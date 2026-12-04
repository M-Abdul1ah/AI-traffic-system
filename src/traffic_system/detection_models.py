"""Data structures returned by the vehicle-detection module."""

from dataclasses import dataclass


@dataclass(frozen=True)
class VehicleDetection:
    """One detected vehicle in an image.

    The bounding box uses pixel coordinates: (x_min, y_min, x_max, y_max).
    """

    class_id: int
    class_name: str
    confidence: float
    bounding_box: tuple[float, float, float, float]

    def __post_init__(self) -> None:
        if self.class_id < 0:
            raise ValueError("class_id must be non-negative.")
        if not self.class_name.strip():
            raise ValueError("class_name cannot be empty.")
        if not 0.0 <= self.confidence <= 1.0:
            raise ValueError("confidence must be between 0 and 1.")
        if len(self.bounding_box) != 4:
            raise ValueError("bounding_box must contain four coordinates.")
        x_min, y_min, x_max, y_max = self.bounding_box
        if x_max < x_min or y_max < y_min:
            raise ValueError("bounding_box maximums must not be below minimums.")
