"""Video and frame-sequence traffic analysis using vehicle detection."""

from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .density import DensityEstimator, TrafficDensity
from .detection import VehicleDetector
from .detection_models import VehicleDetection


@dataclass(frozen=True)
class FrameAnalysis:
    """Detection and density summary for a single analyzed frame."""

    frame_index: int
    vehicle_count: int
    density: TrafficDensity
    detections: tuple[VehicleDetection, ...]
    class_counts: dict[str, int]


@dataclass(frozen=True)
class VideoAnalysisSummary:
    """Aggregated traffic metrics across all analyzed frames."""

    total_frames: int
    analyzed_frames: int
    total_detections: int
    average_vehicle_count: float
    peak_vehicle_count: int
    peak_density: TrafficDensity
    density_distribution: dict[TrafficDensity, int]


class VideoTrafficProcessor:
    """Run vehicle detection and density estimation over frames or videos."""

    def __init__(
        self,
        detector: VehicleDetector,
        density_estimator: DensityEstimator | None = None,
        frame_stride: int = 1,
    ) -> None:
        if frame_stride <= 0:
            raise ValueError("frame_stride must be positive.")
        self.detector = detector
        self.density_estimator = density_estimator or DensityEstimator()
        self.frame_stride = frame_stride

    def analyze_frames(
        self, frames: Iterable[Any]
    ) -> tuple[list[FrameAnalysis], VideoAnalysisSummary]:
        """Analyze an iterable of image frames or paths."""
        analyses: list[FrameAnalysis] = []
        total_frames = 0
        density_counts: Counter[TrafficDensity] = Counter()
        density_order = {
            TrafficDensity.LOW: 0,
            TrafficDensity.MODERATE: 1,
            TrafficDensity.HIGH: 2,
        }

        for frame_index, frame in enumerate(frames):
            total_frames += 1
            if frame_index % self.frame_stride != 0:
                continue

            detections = tuple(self.detector.detect(frame))
            vehicle_count = len(detections)
            density = self.density_estimator.estimate(vehicle_count)
            class_counts = dict(Counter(d.class_name for d in detections))

            density_counts[density] += 1
            analyses.append(
                FrameAnalysis(
                    frame_index=frame_index,
                    vehicle_count=vehicle_count,
                    density=density,
                    detections=detections,
                    class_counts=class_counts,
                )
            )

        analyzed_frames = len(analyses)
        total_detections = sum(item.vehicle_count for item in analyses)
        average_vehicle_count = (
            total_detections / analyzed_frames if analyzed_frames else 0.0
        )
        peak_vehicle_count = max(
            (item.vehicle_count for item in analyses), default=0
        )
        peak_density = max(
            (item.density for item in analyses),
            key=lambda level: density_order[level],
            default=TrafficDensity.LOW,
        )
        distribution = {
            level: density_counts.get(level, 0) for level in TrafficDensity
        }

        summary = VideoAnalysisSummary(
            total_frames=total_frames,
            analyzed_frames=analyzed_frames,
            total_detections=total_detections,
            average_vehicle_count=average_vehicle_count,
            peak_vehicle_count=peak_vehicle_count,
            peak_density=peak_density,
            density_distribution=distribution,
        )
        return analyses, summary

    def analyze_video(
        self, video_path: str | Path, max_frames: int | None = None
    ) -> tuple[list[FrameAnalysis], VideoAnalysisSummary]:
        """Read frames from a video file using OpenCV and analyze them."""
        if max_frames is not None and max_frames <= 0:
            raise ValueError("max_frames must be positive.")

        path = Path(video_path)
        if not path.is_file():
            raise FileNotFoundError(f"Video file not found: {path}")

        try:
            import cv2
        except ImportError as exc:
            raise ImportError(
                "Video file processing requires OpenCV. "
                "Install it with: pip install opencv-python"
            ) from exc

        capture = cv2.VideoCapture(str(path))
        if not capture.isOpened():
            raise ValueError(f"Unable to open video file: {path}")

        def _iter_frames() -> Iterable[Any]:
            count = 0
            try:
                while max_frames is None or count < max_frames:
                    ok, frame = capture.read()
                    if not ok:
                        break
                    yield frame
                    count += 1
            finally:
                capture.release()

        return self.analyze_frames(_iter_frames())
