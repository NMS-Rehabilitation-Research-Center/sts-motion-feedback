from stsapp.core.export import ResearchExport
from stsapp.domain import Participant, ProtocolSettings, TrialRecord


def test_export_creates_required_files(tmp_path):
    participant = Participant("P-test", body_side="right")
    trial = TrialRecord(
        trial_id="T-test",
        participant_id="P-test",
        session_id="S-test",
        trial_type="assessment",
        repetition=1,
        start_timestamp_ms=0.0,
    )
    exporter = ResearchExport(tmp_path)
    exporter.write_participants([participant])
    exporter.write_trials([trial])
    exporter.write_frames([trial])
    exporter.write_events([trial])
    exporter.write_sessions([])
    exporter.write_training_log([])
    exporter.write_protocol(ProtocolSettings())

    assert (tmp_path / "Participants.csv").exists()
    assert (tmp_path / "Trials.csv").exists()
    assert (tmp_path / "Frames.csv").exists()
    assert (tmp_path / "Events.csv").exists()
    assert (tmp_path / "Sessions.csv").exists()
    assert (tmp_path / "Training_Log.csv").exists()
    assert (tmp_path / "Protocol_Settings.json").exists()
