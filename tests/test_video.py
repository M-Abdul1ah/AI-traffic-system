from types import SimpleNamespace

import pytest

from traffic_system import (
    DensityEstimator,
    TrafficDensity,
    VideoTrafficProcessor,
)
from traffic_system.detection import VehicleDetector


class FakeBox:
    def __init__(self, class_id, confidence, coordinates):
        self.cls = [class_id]
        self.conf = [confidence]
        self.xyxy = [coordinates]


class SequenceModel:
    def __init__(self, per_call_boxes):
        self._per_call_boxes = list(per_call_boxes)
        self._index = 0

    def predict(self, **kwargs):
        boxes = self._per_call_boxes[self._index]
        self._index += 1
        return [SimpleNamespace(boxes=boxes)]


def test_video_processor_analyzes_frames_with_stride():
    model = SequenceModel([
        [FakeBox(2, 0.9, [0, 0, 10, 10]), FakeBox(7, 0.8, [1, 1, 20, 20])],
        [FakeBox(2, 0.9, [0, 0, 10, 10])],
    ])
    detector = VehicleDetector(model=model)
    processor = VideoTrafficProcessor(
        detector=detector,
        density_estimator=DensityEstimator(low_max=1, moderate_max=3),
        frame_stride=2,
    )

    analyses, summary = processor.analyze_frames(["f0", "f1", "f2"])

    assert len(analyses) == 2
    assert [a.frame_index for a in analyses] == [0, 2]
    assert analyses[0].vehicle_count == 2
    assert analyses[0].density is TrafficDensity.MODERATE
    assert analyses[0].class_counts == {"car": 1, "truck": 1}
    assert analyses[1].vehicle_count == 1
    assert analyses[1].density is TrafficDensity.LOW

    assert summary.total_frames == 3
    assert summary.analyzed_frames == 2
    assert summary.total_detections == 3
    assert summary.average_vehicle_count == 1.5
    assert summary.peak_vehicle_count == 2
    assert summary.peak_density is TrafficDensity.MODERATE
    assert summary.density_distribution == {
        TrafficDensity.LOW: 1,
        TrafficDensity.MODERATE: 1,
        TrafficDensity.HIGH: 0,
    }


def test_video_processor_handles_empty_frames():
    detector = VehicleDetector(model=SequenceModel([]))
    processor = VideoTrafficProcessor(detector=detector)

    analyses, summary = processor.analyze_frames([])

    assert analyses == []
    assert summary.total_frames == 0
    assert summary.analyzed_frames == 0
    assert summary.average_vehicle_count == 0.0
    assert summary.peak_density is TrafficDensity.LOW


def test_video_processor_validates_stride_and_missing_file():
    detector = VehicleDetector(model=SequenceModel([]))

    with pytest.raises(ValueError):
        VideoTrafficProcessor(detector=detector, frame_stride=0)

    processor = VideoTrafficProcessor(detector=detector)
    with pytest.raises(FileNotFoundError):
        processor.analyze_video("does_not_exist.mp4")
