from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional


@dataclass
class Participant:
    participant_id: str
    group: str = "intervention"
    age: Optional[int] = None
    sex: Optional[str] = None
    height_cm: Optional[float] = None
    weight_kg: Optional[float] = None
    body_side: str = "right"

    @property
    def bmi(self) -> Optional[float]:
        if self.height_cm is None or self.weight_kg is None or self.height_cm <= 0:
            return None
        height_m = self.height_cm / 100.0
        return round(self.weight_kg / (height_m * height_m), 2)


@dataclass
class ProtocolSettings:
    app_version: str = "0.1.0"
    mediapipe_version: str = "unknown"
    capture_fps_target: int = 30
    camera_distance_m: float = 2.4
    camera_lens_height_cm: float = 100.0
    chair_height_cm: float = 43.0
    body_side: str = "right"
    angle_sign: int = 1
    filter_name: str = "moving_average"
    filter_window: int = 3
    thresholds: dict[str, float] = field(default_factory=lambda: {
        "1-2": 45.0,
        "3-4": 40.0,
        "5-6": 35.0,
        "7-8": 30.0,
    })
    rearm_below_threshold_degrees: float = 2.0
    rearm_stability_ms: int = 150
    min_valid_frame_percent: float = 80.0
    max_continuous_tracking_loss_ms: float = 300.0
    standing_upright_angle_max_degrees: float = 5.0
    standing_stability_ms: int = 300
    audio_volume_percent: int = 50


@dataclass
class FrameRecord:
    frame_id: int
    trial_id: str
    timestamp_ms: float
    shoulder_x: Optional[float]
    shoulder_y: Optional[float]
    shoulder_visibility: Optional[float]
    hip_x: Optional[float]
    hip_y: Optional[float]
    hip_visibility: Optional[float]
    raw_angle: Optional[float]
    filtered_angle: Optional[float]
    angular_velocity: Optional[float]
    angular_acceleration: Optional[float]
    valid: bool


@dataclass
class TrialRecord:
    trial_id: str
    participant_id: str
    session_id: str
    trial_type: str
    repetition: int
    start_timestamp_ms: float
    stand_timestamp_ms: Optional[float] = None
    sts_time_s: Optional[float] = None
    theta_max: Optional[float] = None
    theta_min: Optional[float] = None
    rom: Optional[float] = None
    capture_fps: Optional[float] = None
    processing_fps: Optional[float] = None
    valid_frame_percent: Optional[float] = None
    status: str = "pending"
    invalid_reason: str = ""
    frames: list[FrameRecord] = field(default_factory=list)
    events: list[dict] = field(default_factory=list)
