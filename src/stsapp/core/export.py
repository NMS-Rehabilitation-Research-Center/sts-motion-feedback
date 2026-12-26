import csv
import json
from pathlib import Path

from ..domain import Participant, ProtocolSettings, TrialRecord


class ResearchExport:
    def __init__(self, output_dir: Path) -> None:
        self.output_dir = output_dir
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def write_participants(self, participants: list[Participant]) -> Path:
        path = self.output_dir / "Participants.csv"
        with path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=[
                "Participant_ID", "group", "age", "sex", "height_cm", "weight_kg",
                "BMI", "body_side",
            ])
            writer.writeheader()
            for p in participants:
                writer.writerow({
                    "Participant_ID": p.participant_id,
                    "group": p.group,
                    "age": p.age,
                    "sex": p.sex,
                    "height_cm": p.height_cm,
                    "weight_kg": p.weight_kg,
                    "BMI": p.bmi,
                    "body_side": p.body_side,
                })
        return path

    def write_trials(self, trials: list[TrialRecord]) -> Path:
        path = self.output_dir / "Trials.csv"
        fields = [
            "Trial_ID", "Participant_ID", "Session_ID", "type", "repetition",
            "frame_count", "valid_frame_percent", "start_timestamp_ms",
            "stand_timestamp_ms", "sts_time_s", "theta_max", "theta_min", "ROM",
            "capture_fps", "processing_fps", "status", "invalid_reason",
        ]
        with path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fields)
            writer.writeheader()
            for t in trials:
                writer.writerow({
                    "Trial_ID": t.trial_id,
                    "Participant_ID": t.participant_id,
                    "Session_ID": t.session_id,
                    "type": t.trial_type,
                    "repetition": t.repetition,
                    "frame_count": len(t.frames),
                    "valid_frame_percent": t.valid_frame_percent,
                    "start_timestamp_ms": t.start_timestamp_ms,
                    "stand_timestamp_ms": t.stand_timestamp_ms,
                    "sts_time_s": t.sts_time_s,
                    "theta_max": t.theta_max,
                    "theta_min": t.theta_min,
                    "ROM": t.rom,
                    "capture_fps": t.capture_fps,
                    "processing_fps": t.processing_fps,
                    "status": t.status,
                    "invalid_reason": t.invalid_reason,
                })
        return path

    def write_frames(self, trials: list[TrialRecord]) -> Path:
        path = self.output_dir / "Frames.csv"
        fields = [
            "Frame_ID", "Trial_ID", "Timestamp_ms", "shoulder_x", "shoulder_y",
            "shoulder_visibility", "hip_x", "hip_y", "hip_visibility",
            "raw_angle", "filtered_angle", "angular_velocity",
            "angular_acceleration", "valid",
        ]
        with path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fields)
            writer.writeheader()
            for trial in trials:
                for frame in trial.frames:
                    writer.writerow({
                        "Frame_ID": frame.frame_id,
                        "Trial_ID": frame.trial_id,
                        "Timestamp_ms": frame.timestamp_ms,
                        "shoulder_x": frame.shoulder_x,
                        "shoulder_y": frame.shoulder_y,
                        "shoulder_visibility": frame.shoulder_visibility,
                        "hip_x": frame.hip_x,
                        "hip_y": frame.hip_y,
                        "hip_visibility": frame.hip_visibility,
                        "raw_angle": frame.raw_angle,
                        "filtered_angle": frame.filtered_angle,
                        "angular_velocity": frame.angular_velocity,
                        "angular_acceleration": frame.angular_acceleration,
                        "valid": frame.valid,
                    })
        return path

    def write_events(self, trials: list[TrialRecord]) -> Path:
        path = self.output_dir / "Events.csv"
        fields = [
            "Event_ID", "Trial_ID", "Timestamp_ms", "event_type", "angle",
            "threshold", "audio_command_sent", "audio_playback_started",
            "audio_type", "playback_delay_ms", "reason",
        ]
        with path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fields)
            writer.writeheader()
            for trial in trials:
                for event_id, event in enumerate(trial.events, start=1):
                    writer.writerow({
                        "Event_ID": f"{trial.trial_id}-{event_id}",
                        "Trial_ID": trial.trial_id,
                        "Timestamp_ms": event.get("timestamp_ms"),
                        "event_type": event.get("event_type"),
                        "angle": event.get("angle"),
                        "threshold": event.get("threshold"),
                        "audio_command_sent": event.get("audio_command_sent"),
                        "audio_playback_started": event.get("audio_playback_started"),
                        "audio_type": event.get("audio_type"),
                        "playback_delay_ms": event.get("playback_delay_ms"),
                        "reason": event.get("reason"),
                    })
        return path

    def write_sessions(self, sessions: list[dict]) -> Path:
        path = self.output_dir / "Sessions.csv"
        fields = [
            "Session_ID", "Participant_ID", "date", "session_number", "week",
            "group", "mode", "threshold", "status", "therapist",
        ]
        with path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fields)
            writer.writeheader()
            for session in sessions:
                writer.writerow({field: session.get(field) for field in fields})
        return path

    def write_training_log(self, records: list[dict]) -> Path:
        path = self.output_dir / "Training_Log.csv"
        fields = [
            "Session_ID", "set_number", "repetition", "rest_seconds",
            "planned_volume", "performed_volume", "progress_decision",
            "therapist_confirmed", "stop_reason",
        ]
        with path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fields)
            writer.writeheader()
            for record in records:
                writer.writerow({field: record.get(field) for field in fields})
        return path

    def write_protocol(self, settings: ProtocolSettings) -> Path:
        path = self.output_dir / "Protocol_Settings.json"
        path.write_text(json.dumps(settings.__dict__, ensure_ascii=False, indent=2), encoding="utf-8")
        return path
