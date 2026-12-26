import math
from collections import deque
from typing import Iterable, Optional


def trunk_angle(
    shoulder_x: float,
    shoulder_y: float,
    hip_x: float,
    hip_y: float,
    sign: int = 1,
) -> float:
    angle = math.degrees(math.atan2(shoulder_x - hip_x, hip_y - shoulder_y))
    return float(sign * angle)


class MovingAverageFilter:
    def __init__(self, window: int = 3) -> None:
        if window < 1:
            raise ValueError("window must be at least 1")
        self.window = window
        self.values: deque[float] = deque(maxlen=window)

    def update(self, value: Optional[float]) -> Optional[float]:
        if value is not None:
            self.values.append(value)
        if not self.values:
            return None
        return sum(self.values) / len(self.values)


def derivatives(
    angles: Iterable[Optional[float]],
    timestamps_ms: Iterable[float],
) -> tuple[list[Optional[float]], list[Optional[float]]]:
    angle_list = list(angles)
    time_list = list(timestamps_ms)
    velocities: list[Optional[float]] = [None] * len(angle_list)
    accelerations: list[Optional[float]] = [None] * len(angle_list)

    for i in range(1, len(angle_list)):
        dt = (time_list[i] - time_list[i - 1]) / 1000.0
        if dt <= 0 or angle_list[i] is None or angle_list[i - 1] is None:
            continue
        velocities[i] = (angle_list[i] - angle_list[i - 1]) / dt

    for i in range(2, len(velocities)):
        dt = (time_list[i] - time_list[i - 1]) / 1000.0
        if dt <= 0 or velocities[i] is None or velocities[i - 1] is None:
            continue
        accelerations[i] = (velocities[i] - velocities[i - 1]) / dt
    return velocities, accelerations
