from dataclasses import dataclass
from typing import Optional

import cv2
import mediapipe as mp


@dataclass
class PoseFrame:
    timestamp_ms: float
    shoulder_x: Optional[float]
    shoulder_y: Optional[float]
    shoulder_visibility: Optional[float]
    hip_x: Optional[float]
    hip_y: Optional[float]
    hip_visibility: Optional[float]
    valid: bool
    invalid_reason: str


class PoseProcessor:
    def __init__(self, body_side: str = "right", min_visibility: float = 0.5) -> None:
        self.body_side = body_side
        self.min_visibility = min_visibility
        mp_pose = mp.solutions.pose
        self.pose = mp_pose.Pose(
            static_image_mode=False,
            model_complexity=1,
            smooth_landmarks=True,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5,
        )
        self.shoulder_index = 12 if body_side == "right" else 11
        self.hip_index = 24 if body_side == "right" else 23

    def process(self, frame, timestamp_ms: float) -> tuple[object, PoseFrame]:
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        result = self.pose.process(rgb)
        if not result.pose_landmarks:
            return frame, PoseFrame(
                timestamp_ms, None, None, None, None, None, None, False,
                "pose_not_detected",
            )

        landmarks = result.pose_landmarks.landmark
        shoulder = landmarks[self.shoulder_index]
        hip = landmarks[self.hip_index]
        sx, sy = shoulder.x, shoulder.y
        hx, hy = hip.x, hip.y
        sv = getattr(shoulder, "visibility", None)
        hv = getattr(hip, "visibility", None)
        sv = float(sv) if sv is not None else None
        hv = float(hv) if hv is not None else None

        if sv is None or hv is None:
            reason = "visibility_unavailable"
            valid = False
        elif sv < self.min_visibility or hv < self.min_visibility:
            reason = "shoulder_or_hip_visibility_low"
            valid = False
        elif sx < 0 or sx > 1 or hx < 0 or hx > 1 or sy < 0 or sy > 1 or hy < 0 or hy > 1:
            reason = "shoulder_or_hip_out_of_frame"
            valid = False
        else:
            reason = ""
            valid = True

        h, w = frame.shape[:2]
        if result.pose_landmarks:
            cv2.circle(frame, (int(sx * w), int(sy * h)), 5, (0, 255, 255), -1)
            cv2.circle(frame, (int(hx * w), int(hy * h)), 5, (255, 0, 255), -1)
        return frame, PoseFrame(
            timestamp_ms, sx, sy, sv, hx, hy, hv, valid, reason
        )

    def close(self) -> None:
        self.pose.close()
