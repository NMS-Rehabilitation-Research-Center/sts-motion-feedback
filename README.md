# STS Motion Feedback

PySide6 desktop application for standardized sit-to-stand video capture, MediaPipe
pose tracking, trunk-flexion feedback, and research data export.

## Run

```bash
uv sync
uv run sts-motion-feedback
```

Protocol values and unresolved scientific choices are stored in
`Protocol_Settings.json`. The application never substitutes a pilot setting for a
confirmed research threshold.
