import uuid
from typing import Optional

from .geometry import MovingAverageFilter, derivatives, trunk_angle


class TrialProcessor:
    def __init__(self, sign: int = 1, filter_window: int = 3) -> None:
        self.sign = sign
        self.filter = MovingAverageFilter(filter_window)
        self.raw_angles: list[Optional[float]] = []
        self.filtered_angles: list[Optional[float]] = []
        self.timestamps_ms: list[float] = []
        self.valid: list[bool] = []

    def update(self, pose, frame_index: int) -> Optional[float]:
        raw = None
        if pose.valid:
            raw = trunk_angle(
                pose.shoulder_x,
                pose.shoulder_y,
                pose.hip_x,
                pose.hip_y,
                self.sign,
            )
        filtered = self.filter.update(raw)
        self.raw_angles.append(raw)
        self.filtered_angles.append(filtered)
        self.timestamps_ms.append(pose.timestamp_ms)
        self.valid.append(pose.valid)
        return filtered

    def metrics(self) -> dict:
        valid_angles = [
            angle for angle, is_valid in zip(self.filtered_angles, self.valid)
            if is_valid and angle is not None
        ]
        if not valid_angles:
            return {
                "theta_max": None,
                "theta_min": None,
                "rom": None,
                "valid_frame_percent": 0.0,
            }
        velocities, accelerations = derivatives(self.filtered_angles, self.timestamps_ms)
        theta_max = max(valid_angles)
        theta_min = min(valid_angles)
        return {
            "theta_max": theta_max,
            "theta_min": theta_min,
            "rom": theta_max - theta_min,
            "valid_frame_percent": 100.0 * sum(self.valid) / len(self.valid),
            "velocities": velocities,
            "accelerations": accelerations,
        }
