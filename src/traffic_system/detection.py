"""Optional YOLO-based vehicle detection.

The Ultralytics dependency is imported only when a detector is constructed,
so the core traffic simulator remains usable without installing AI extras.
"""

from pathlib import Path
from typing import Any

from .detection_models import VehicleDetection


# COCO class IDs used by common YOLO pretrained models.
VEHICLE_CLASSES = {
    2: "car",
    3: "motorcycle",
    5: "bus",
    7: "truck",
}


class VehicleDetector:
    """Detect cars, motorcycles, buses, and trucks in an image or frame."""

    def __init__(
        self,
        model_name: str = "yolo11n.pt",
        confidence_threshold: float = 0.25,
        device: str = "cpu",
        model: Any | None = None,
    ) -> None:
        if not 0.0 <= confidence_threshold <= 1.0:
            raise ValueError("confidence_threshold must be between 0 and 1.")
        if model is None:
            try:
                from ultralytics import YOLO
            except ImportError as exc:
                raise ImportError(
                    "Vehicle detection requires the optional AI dependencies. "
                    'Install them with: pip install -e ".[ai]"'
                ) from exc
            model = YOLO(model_name)

        self.model = model
        self.confidence_threshold = confidence_threshold
        self.device = device

    def detect(self, source: str | Path | Any) -> list[VehicleDetection]:
        """Return supported vehicle detections for an image or video frame."""
        results = self.model.predict(
            source=source,
            conf=self.confidence_threshold,
            device=self.device,
            verbose=False,
        )
        detections: list[VehicleDetection] = []

        for result in results:
            boxes = getattr(result, "boxes", None)
            if boxes is None:
                continue

            for box in boxes:
                class_id = int(self._scalar(box.cls))
                class_name = VEHICLE_CLASSES.get(class_id)
                if class_name is None:
                    continue

                confidence = float(self._scalar(box.conf))
                coordinates = self._coordinates(box.xyxy)
                detections.append(
                    VehicleDetection(
                        class_id=class_id,
                        class_name=class_name,
                        confidence=confidence,
                        bounding_box=coordinates,
                    )
                )

        return detections

    @staticmethod
    def _scalar(value: Any) -> float:
        """Convert a tensor-like single value to a Python float."""
        if hasattr(value, "item"):
            value = value.item()
        elif isinstance(value, (list, tuple)) and len(value) == 1:
            value = value[0]
        return float(value)

    @staticmethod
    def _coordinates(value: Any) -> tuple[float, float, float, float]:
        """Convert a YOLO xyxy tensor/list into four Python coordinates."""
        if hasattr(value, "tolist"):
            value = value.tolist()
        while len(value) == 1 and isinstance(value[0], (list, tuple)):
            value = value[0]
        if len(value) != 4:
            raise ValueError("A bounding box must contain exactly four coordinates.")
        return tuple(float(coordinate) for coordinate in value)
