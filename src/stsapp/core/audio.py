import platform
import time


class AudioFeedback:
    def __init__(self, volume_percent: int = 50) -> None:
        self.volume_percent = max(0, min(100, volume_percent))
        self._qt = None

    def start_qt(self) -> None:
        try:
            from PySide6.QtMultimedia import QSoundEffect
            from PySide6.QtCore import QUrl
            self._qt = QSoundEffect()
            self._qt.setVolume(self.volume_percent / 100.0)
            # Generated WAV assets can replace this URL in a packaged build.
            self._qt.setSource(QUrl())
        except Exception:
            self._qt = None

    def beep(self) -> float:
        sent_ms = time.perf_counter() * 1000.0
        try:
            if platform.system() == "Windows":
                import winsound
                winsound.Beep(1000, 80)
                started_ms = time.perf_counter() * 1000.0
                return started_ms - sent_ms
            if platform.system() == "Linux":
                import subprocess
                subprocess.Popen(
                    ["paplay", "/usr/share/sounds/freedesktop/stereo/complete.oga"],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
                started_ms = time.perf_counter() * 1000.0
                return started_ms - sent_ms
        except Exception:
            pass
        return float("nan")
