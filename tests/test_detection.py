from types import SimpleNamespace

import pytest

from traffic_system.detection import VehicleDetector
from traffic_system.detection_models import VehicleDetection
from traffic_system.density import DensityEstimator, TrafficDensity


class FakeBox:
    def __init__(self, class_id, confidence, coordinates):
        self.cls = [class_id]
        self.conf = [confidence]
        self.xyxy = [coordinates]


class FakeModel:
    def __init__(self, results):
        self.results = results
        self.calls = []

    def predict(self, **kwargs):
        self.calls.append(kwargs)
        return self.results


def test_vehicle_detection_model_validates_values():
    detection = VehicleDetection(2, "car", 0.9, (1, 2, 30, 40))
    assert detection.class_name == "car"
    assert detection.confidence == 0.9


def test_vehicle_detection_rejects_invalid_confidence():
    with pytest.raises(ValueError):
        VehicleDetection(2, "car", 1.5, (1, 2, 30, 40))


def test_detector_returns_supported_vehicle_classes():
    fake_model = FakeModel([
        SimpleNamespace(boxes=[
            FakeBox(2, 0.95, [10, 20, 100, 120]),
            FakeBox(3, 0.88, [30, 40, 80, 90]),
            FakeBox(0, 0.99, [1, 1, 10, 10]),
        ])
    ])
    detector = VehicleDetector(model=fake_model)

    detections = detector.detect("sample.jpg")

    assert [item.class_name for item in detections] == ["car", "motorcycle"]
    assert detections[0].bounding_box == (10.0, 20.0, 100.0, 120.0)
    assert fake_model.calls[0]["device"] == "cpu"


def test_detector_handles_missing_boxes():
    detector = VehicleDetector(model=FakeModel([SimpleNamespace(boxes=None)]))
    assert detector.detect("sample.jpg") == []


def test_detector_rejects_invalid_confidence_threshold():
    with pytest.raises(ValueError):
        VehicleDetector(model=FakeModel([]), confidence_threshold=1.1)


def test_density_estimator_boundaries():
    estimator = DensityEstimator()
    assert estimator.estimate(0) is TrafficDensity.LOW
    assert estimator.estimate(5) is TrafficDensity.LOW
    assert estimator.estimate(6) is TrafficDensity.MODERATE
    assert estimator.estimate(15) is TrafficDensity.MODERATE
    assert estimator.estimate(16) is TrafficDensity.HIGH


def test_density_estimator_rejects_negative_count():
    with pytest.raises(ValueError):
        DensityEstimator().estimate(-1)


def test_density_estimator_validates_thresholds():
    with pytest.raises(ValueError):
        DensityEstimator(low_max=10, moderate_max=5)
