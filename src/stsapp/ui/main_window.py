import time
import uuid
from pathlib import Path

import cv2
from PySide6.QtCore import QTimer
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from ..core.audio import AudioFeedback
from ..core.export import ResearchExport
from ..core.pose_processor import PoseProcessor
from ..core.trial import TrialProcessor
from ..domain import Participant, ProtocolSettings, TrialRecord, FrameRecord


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("STS Motion Feedback")
        self.resize(1280, 760)

        self.settings = ProtocolSettings()
        self.participants: list[Participant] = []
        self.trials: list[TrialRecord] = []
        self.session_id = str(uuid.uuid4())
        self.capture = None
        self.processor = None
        self.trial_processor = None
        self.current_trial = None
        self.writer = None
        self.audio = AudioFeedback(self.settings.audio_volume_percent)
        self.alert_armed = True
        self.rearm_entered_ms = None
        self.frame_index = 0
        self.processing_times_ms = []
        self.capture_times_ms = []

        root = QWidget()
        layout = QHBoxLayout(root)
        left = QVBoxLayout()
        right = QVBoxLayout()
        layout.addLayout(left, 3)
        layout.addLayout(right, 1)
        self.setCentralWidget(root)

        self.video = QLabel("Camera preview")
        self.video.setMinimumSize(800, 600)
        self.video.setScaledContents(True)
        left.addWidget(self.video)

        participant_box = QGroupBox("Participant and protocol")
        form = QFormLayout(participant_box)
        self.participant_id = QLineEdit()
        self.participant_id.setText(f"P-{uuid.uuid4().hex[:8]}")
        self.group = QComboBox()
        self.group.addItems(["intervention", "control"])
        self.mode = QComboBox()
        self.mode.addItems(["training", "assessment", "calibration"])
        self.side = QComboBox()
        self.side.addItems(["right", "left"])
        self.week = QSpinBox()
        self.week.setRange(1, 8)
        self.week.setValue(1)
        self.repetition = QSpinBox()
        self.repetition.setRange(1, 3)
        form.addRow("Participant ID", self.participant_id)
        form.addRow("Group", self.group)
        form.addRow("Mode", self.mode)
        form.addRow("Body side", self.side)
        form.addRow("Intervention week", self.week)
        form.addRow("Repetition", self.repetition)
        right.addWidget(participant_box)

        camera_box = QGroupBox("Camera")
        camera_layout = QVBoxLayout(camera_box)
        self.camera_index = QSpinBox()
        self.camera_index.setRange(0, 10)
        self.start_camera_button = QPushButton("Start camera")
        self.start_camera_button.clicked.connect(self.toggle_camera)
        camera_layout.addWidget(QLabel("Camera index"))
        camera_layout.addWidget(self.camera_index)
        camera_layout.addWidget(self.start_camera_button)
        right.addWidget(camera_box)

        trial_box = QGroupBox("Trial")
        trial_layout = QVBoxLayout(trial_box)
        self.feedback_enabled = QCheckBox("Corrective feedback enabled")
        self.feedback_enabled.setChecked(False)
        self.start_button = QPushButton("Mark movement start")
        self.stand_button = QPushButton("Mark standing complete")
        self.finish_button = QPushButton("Finish and save trial")
        self.start_button.clicked.connect(self.mark_start)
        self.stand_button.clicked.connect(self.mark_stand)
        self.finish_button.clicked.connect(self.finish_trial)
        trial_layout.addWidget(self.feedback_enabled)
        trial_layout.addWidget(self.start_button)
        trial_layout.addWidget(self.stand_button)
        trial_layout.addWidget(self.finish_button)
        right.addWidget(trial_box)

        status_box = QGroupBox("Status")
        status_layout = QVBoxLayout(status_box)
        self.angle_label = QLabel("Angle: --")
        self.valid_label = QLabel("Tracking: --")
        self.threshold_label = QLabel("Threshold: --")
        self.audio_label = QLabel("Audio: off")
        status_layout.addWidget(self.angle_label)
        status_layout.addWidget(self.valid_label)
        status_layout.addWidget(self.threshold_label)
        status_layout.addWidget(self.audio_label)
        right.addWidget(status_box)

        export_box = QGroupBox("Export")
        export_layout = QVBoxLayout(export_box)
        self.export_button = QPushButton("Export CSV and JSON")
        self.export_button.clicked.connect(self.export)
        export_layout.addWidget(self.export_button)
        right.addWidget(export_box)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_frame)

    def threshold_for_week(self) -> float:
        week = self.week.value()
        if week <= 2:
            return 45.0
        if week <= 4:
            return 40.0
        if week <= 6:
            return 35.0
        return 30.0

    def toggle_camera(self) -> None:
        if self.capture is None:
            self.capture = cv2.VideoCapture(self.camera_index.value())
            if not self.capture.isOpened():
                self.capture.release()
                self.capture = None
                QMessageBox.warning(self, "Camera", "Unable to open the selected camera.")
                return
            self.capture.set(cv2.CAP_PROP_FPS, self.settings.capture_fps_target)
            self.processor = PoseProcessor(body_side=self.side.currentText())
            self.trial_processor = TrialProcessor(
                sign=self.settings.angle_sign,
                filter_window=self.settings.filter_window,
            )
            self.frame_index = 0
            self.alert_armed = True
            self.rearm_entered_ms = None
            self.current_trial = None
            self.capture_times_ms = []
            self.processing_times_ms = []
            self.timer.start(max(1, 1000 // self.settings.capture_fps_target))
            self.start_camera_button.setText("Stop camera")
        else:
            self.timer.stop()
            if self.writer is not None:
                self.writer.release()
                self.writer = None
            self.capture.release()
            self.capture = None
            if self.processor is not None:
                self.processor.close()
                self.processor = None
            self.start_camera_button.setText("Start camera")

    def mark_start(self) -> None:
        if self.capture is None:
            return
        now_ms = time.perf_counter() * 1000.0
        participant_id = self.participant_id.text().strip()
        trial_id = str(uuid.uuid4())
        self.current_trial = TrialRecord(
            trial_id=trial_id,
            participant_id=participant_id,
            session_id=self.session_id,
            trial_type=self.mode.currentText(),
            repetition=self.repetition.value(),
            start_timestamp_ms=now_ms,
        )
        self.trial_processor = TrialProcessor(
            sign=self.settings.angle_sign,
            filter_window=self.settings.filter_window,
        )
        self.frame_index = 0
        self.alert_armed = True
        self.rearm_entered_ms = None

        output_dir = Path.home() / "STS_Research_Data" / participant_id
        output_dir.mkdir(parents=True, exist_ok=True)
        raw_path = output_dir / f"{trial_id}.avi"
        fps = self.capture.get(cv2.CAP_PROP_FPS) or self.settings.capture_fps_target
        width = int(self.capture.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(self.capture.get(cv2.CAP_PROP_FRAME_HEIGHT))
        self.writer = cv2.VideoWriter(
            str(raw_path),
            cv2.VideoWriter_fourcc(*"MJPG"),
            fps,
            (width, height),
        )
        if not self.writer.isOpened():
            QMessageBox.warning(self, "Video", "Unable to open raw video writer.")
            self.writer = None

    def mark_stand(self) -> None:
        if self.current_trial is not None:
            now_ms = time.perf_counter() * 1000.0
            self.current_trial.stand_timestamp_ms = now_ms
            self.current_trial.sts_time_s = (
                now_ms - self.current_trial.start_timestamp_ms
            ) / 1000.0

    def feedback_allowed(self) -> bool:
        return (
            self.mode.currentText() == "training"
            and self.group.currentText() == "intervention"
            and self.feedback_enabled.isChecked()
        )

    def update_frame(self) -> None:
        if self.capture is None:
            return
        ok, frame = self.capture.read()
        if not ok:
            return
        capture_ms = time.perf_counter() * 1000.0
        self.capture_times_ms.append(capture_ms)
        processed_frame, pose = self.processor.process(frame, capture_ms)
        processing_ms = time.perf_counter() * 1000.0
        self.processing_times_ms.append(processing_ms - capture_ms)

        angle = self.trial_processor.update(pose, self.frame_index)
        threshold = self.threshold_for_week()
        self.angle_label.setText(
            f"Angle: {angle:.1f} deg" if angle is not None else "Angle: --"
        )
        self.valid_label.setText(
            "Tracking: valid" if pose.valid else f"Tracking: {pose.invalid_reason}"
        )
        self.threshold_label.setText(f"Threshold: {threshold:.1f} deg")

        if self.writer is not None:
            self.writer.write(frame)

        if pose.valid and angle is not None:
            if angle > threshold:
                if self.alert_armed and self.feedback_allowed():
                    command_sent_ms = time.perf_counter() * 1000.0
                    delay_ms = self.audio.beep()
                    playback_started_ms = (
                        command_sent_ms + delay_ms
                        if delay_ms == delay_ms
                        else None
                    )
                    if self.current_trial is not None:
                        self.current_trial.events.append({
                            "timestamp_ms": capture_ms,
                            "event_type": "threshold_crossing",
                            "angle": angle,
                            "threshold": threshold,
                            "audio_command_sent": command_sent_ms,
                            "audio_playback_started": playback_started_ms,
                            "audio_type": "short_beep",
                            "playback_delay_ms": delay_ms,
                            "reason": "first_valid_frame_above_threshold",
                        })
                    self.alert_armed = False
                    self.rearm_entered_ms = None
                    self.audio_label.setText("Audio: beep sent")
                elif not self.feedback_allowed():
                    self.audio_label.setText("Audio: muted")
            else:
                rearm_limit = threshold - self.settings.rearm_below_threshold_degrees
                if not self.alert_armed and angle <= rearm_limit:
                    if self.rearm_entered_ms is None:
                        self.rearm_entered_ms = capture_ms
                    elif (
                        capture_ms - self.rearm_entered_ms
                        >= self.settings.rearm_stability_ms
                    ):
                        self.alert_armed = True
                        self.rearm_entered_ms = None
                elif not self.alert_armed:
                    self.rearm_entered_ms = None

        if self.current_trial is not None:
            self.current_trial.events.extend([])
            self.current_trial.frames.append(
                FrameRecord(
                    frame_id=self.frame_index,
                    trial_id=self.current_trial.trial_id,
                    timestamp_ms=capture_ms,
                    shoulder_x=pose.shoulder_x,
                    shoulder_y=pose.shoulder_y,
                    shoulder_visibility=pose.shoulder_visibility,
                    hip_x=pose.hip_x,
                    hip_y=pose.hip_y,
                    hip_visibility=pose.hip_visibility,
                    raw_angle=self.trial_processor.raw_angles[-1],
                    filtered_angle=angle,
                    angular_velocity=None,
                    angular_acceleration=None,
                    valid=pose.valid,
                )
            )

        rgb = cv2.cvtColor(processed_frame, cv2.COLOR_BGR2RGB)
        h, w, ch = rgb.shape
        image = QImage(rgb.data, w, h, ch * w, QImage.Format.Format_RGB888)
        self.video.setPixmap(QPixmap.fromImage(image))
        self.frame_index += 1

    def finish_trial(self) -> None:
        if self.current_trial is None:
            QMessageBox.information(self, "Trial", "Start a trial first.")
            return
        metrics = self.trial_processor.metrics()
        valid_angles = [
            r.filtered_angle
            for r in self.current_trial.frames
            if r.valid and r.filtered_angle is not None
        ]
        velocities, accelerations = self.trial_processor.metrics().get(
            "velocities", []
        ), self.trial_processor.metrics().get("accelerations", [])
        for i, frame in enumerate(self.current_trial.frames):
            frame.angular_velocity = velocities[i] if i < len(velocities) else None
            frame.angular_acceleration = accelerations[i] if i < len(accelerations) else None

        self.current_trial.theta_max = metrics["theta_max"]
        self.current_trial.theta_min = metrics["theta_min"]
        self.current_trial.rom = metrics["rom"]
        self.current_trial.valid_frame_percent = metrics["valid_frame_percent"]
        self.current_trial.capture_fps = (
            1000.0 * len(self.capture_times_ms)
            / max(1.0, self.capture_times_ms[-1] - self.capture_times_ms[0])
            if len(self.capture_times_ms) >= 2
            else None
        )
        if self.processing_times_ms:
            processing_duration_s = sum(self.processing_times_ms) / 1000.0
            self.current_trial.processing_fps = (
                len(self.processing_times_ms) / processing_duration_s
                if processing_duration_s > 0
                else None
            )
        if metrics["valid_frame_percent"] < self.settings.min_valid_frame_percent:
            self.current_trial.status = "invalid"
            self.current_trial.invalid_reason = "valid_frame_percent_below_pilot_threshold"
        else:
            self.current_trial.status = "valid"
        self.trials.append(self.current_trial)

        if self.writer is not None:
            self.writer.release()
            self.writer = None
        QMessageBox.information(
            self,
            "Trial saved",
            f"Trial {self.current_trial.trial_id} saved as raw video and in-memory records.",
        )
        self.current_trial = None

    def export(self) -> None:
        participant_id = self.participant_id.text().strip()
        output_dir = Path.home() / "STS_Research_Data" / participant_id
        exporter = ResearchExport(output_dir)
        participant = Participant(
            participant_id=participant_id,
            group=self.group.currentText(),
            body_side=self.side.currentText(),
        )
        self.participants = [participant]
        exporter.write_participants(self.participants)
        exporter.write_trials(self.trials)
        exporter.write_frames(self.trials)
        exporter.write_events(self.trials)
        exporter.write_sessions([{
            "Session_ID": self.session_id,
            "Participant_ID": participant_id,
            "date": time.strftime("%Y-%m-%d"),
            "session_number": "",
            "week": self.week.value(),
            "group": self.group.currentText(),
            "mode": self.mode.currentText(),
            "threshold": self.threshold_for_week(),
            "status": "complete" if self.trials else "started",
            "therapist": "",
        }])
        exporter.write_training_log([])
        exporter.write_protocol(self.settings)
        QMessageBox.information(self, "Export", f"Exported data to:\n{output_dir}")
