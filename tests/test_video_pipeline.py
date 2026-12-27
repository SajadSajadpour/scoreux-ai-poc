import csv
import sys

import numpy as np
import pytest

from scoreux.errors import AnalysisError
from scoreux.model import DEFAULT_MODEL
from scoreux.pipeline import analyze, load_result
from scoreux.schema import Config, Landmark
from scoreux.video import VideoWriter, frames, inspect, local_file


@pytest.fixture
def clip(tmp_path):
    """Synthetic blank frames: no human footage and no claimed serve analysis."""
    path = tmp_path / "synthetic_blank.mp4"
    writer = VideoWriter(path, 320, 240)
    for t, duration in [(0, 0.04), (0.04, 0.06), (0.10, 0.03), (0.13, 0.07)]:
        writer.write(np.zeros((240, 320, 3), dtype=np.uint8), t, duration)
    writer.close()
    return path


def test_variable_timing_round_trip(clip):
    decoded = list(frames(clip))
    assert [f.timestamp for f in decoded] == pytest.approx([0, 0.04, 0.10, 0.13], abs=1e-6)
    assert decoded[-1].duration == pytest.approx(0.07, abs=1e-6)
    info = inspect(clip)
    assert info.duration_s == pytest.approx(0.2)
    assert info.frame_count == 4


def test_local_path_errors(tmp_path):
    for path, code in [
        ("https://example.org/a.mp4", "local_only"),
        (tmp_path / "absent.mp4", "file_missing"),
    ]:
        with pytest.raises(AnalysisError) as err:
            local_file(path)
        assert err.value.code == code
    bad = tmp_path / "bad.mp4"
    bad.write_text("not a video")
    with pytest.raises(AnalysisError, match="Cannot decode"):
        inspect(bad)


class SyntheticEngine:
    """Explicit test double: predictable missing frame followed by geometry."""

    def __init__(self, _):
        pass

    def detect(self, rgb, timestamp_ms):
        if timestamp_ms == 40:
            return 0, []
        p = [Landmark(x=0.5, y=0.5, visibility=1, presence=1) for _ in range(33)]
        for index, xy in zip((23, 25, 27), [(0.5, 0.2), (0.5, 0.5), (0.8, 0.5)]):
            p[index] = Landmark(x=xy[0], y=xy[1], visibility=1, presence=1)
        return 1, p

    def close(self):
        pass


def test_pipeline_export_missing_data_and_atomic_commit(clip, tmp_path, monkeypatch):
    monkeypatch.setattr("scoreux.inference.PoseEngine", SyntheticEngine)
    monkeypatch.setattr(
        "scoreux.pipeline.metadata", lambda _: {"version": "TEST DOUBLE", "sha256": "test"}
    )
    folder = analyze(
        clip, Config(start_s=0.04, end_s=0.2, clip_role="synthetic_test"), tmp_path / "out"
    )
    result = load_result(folder)
    assert result.config.clip_role == "synthetic_test"
    assert len(result.observations) == 3
    assert result.observations[0].measurement.flexion_deg is None
    assert result.valid_fraction == pytest.approx(2 / 3)
    assert [f.timestamp for f in frames(folder / "annotated.mp4")] == pytest.approx([0, 0.06, 0.09])
    assert inspect(folder / "annotated.mp4").duration_s == pytest.approx(0.16)
    with (folder / "measurements.csv").open() as f:
        rows = list(csv.DictReader(f))
    assert rows[0]["estimated_image_plane_flexion_deg"] == ""
    assert rows[0]["reasons"] == "no_pose"
    assert not list(folder.parent.glob(".partial*"))
    (folder / "measurements.csv").write_text("changed")
    with pytest.raises(AnalysisError):
        load_result(folder)


def test_failed_run_is_not_published(clip, tmp_path, monkeypatch):
    class FailingEngine(SyntheticEngine):
        def detect(self, *args):
            raise RuntimeError("test inference failure")

    monkeypatch.setattr("scoreux.inference.PoseEngine", FailingEngine)
    monkeypatch.setattr("scoreux.pipeline.metadata", lambda _: {})
    with pytest.raises(AnalysisError, match="test inference failure"):
        analyze(clip, Config(start_s=0, end_s=0.2), tmp_path / "out")
    assert list((tmp_path / "out").iterdir()) == []


def test_segment_bounds(clip, tmp_path):
    with pytest.raises(AnalysisError) as err:
        analyze(clip, Config(start_s=0, end_s=1), tmp_path)
    assert err.value.code == "segment_bounds"


@pytest.mark.model
def test_actual_pretrained_inference_on_blank_video(clip, tmp_path):
    if not DEFAULT_MODEL.exists():
        pytest.skip("Download official model first")
    folder = analyze(
        clip, Config(start_s=0, end_s=0.2, clip_role="synthetic_test"), tmp_path / "real_engine"
    )
    result = load_result(folder)
    assert result.valid_fraction == 0
    assert all(o.measurement.reasons == ["no_pose"] for o in result.observations)
    assert result.model["sha256"] and result.processing_seconds > 0
    assert "mediapipe" not in sys.modules and "cv2" not in sys.modules


@pytest.mark.model
def test_worker_native_libraries_do_not_collide():
    from scoreux.inference import PoseEngine

    if not DEFAULT_MODEL.exists():
        pytest.skip("Download official model first")
    engine = PoseEngine(DEFAULT_MODEL)
    try:
        count, points = engine.detect(np.zeros((240, 320, 3), dtype=np.uint8), 0)
        assert count == 0 and points == []
        engine.log.seek(0)
        log = engine.log.read().decode(errors="replace")
        assert "implemented in both" not in log
        assert "PyAV" not in log
    finally:
        engine.close()


def test_playback_contains_preparation_and_whole_body_export(clip, tmp_path, monkeypatch):
    monkeypatch.setattr("scoreux.inference.PoseEngine", SyntheticEngine)
    monkeypatch.setattr(
        "scoreux.pipeline.metadata", lambda _: {"version": "TEST DOUBLE", "sha256": "test"}
    )
    folder = analyze(
        clip,
        Config(
            start_s=0.04,
            end_s=0.1,
            playback_start_s=0,
            playback_end_s=0.2,
            clip_role="synthetic_test",
        ),
        tmp_path / "out",
    )
    result = load_result(folder)
    assert len(result.observations) == 4
    assert [o.in_preparation for o in result.observations] == [False, True, False, False]
    assert len(result.observations[0].measurements) == 7
    with (folder / "whole_body.csv").open() as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 28
    assert all(row["value_deg"] == "" for row in rows if row["valid"] == "False")


def test_automatic_entire_clip_has_no_manual_phase(clip, tmp_path, monkeypatch):
    monkeypatch.setattr("scoreux.inference.PoseEngine", SyntheticEngine)
    monkeypatch.setattr(
        "scoreux.pipeline.metadata", lambda _: {"version": "TEST DOUBLE", "sha256": "test"}
    )
    folder = analyze(
        clip,
        Config(
            start_s=0,
            end_s=0.2,
            segment_selection="automatic_full_clip",
            clip_role="synthetic_test",
        ),
        tmp_path / "auto",
    )
    result = load_result(folder)
    assert len(result.observations) == 4
    assert not any(o.in_preparation for o in result.observations)
    assert result.feedback["scope"] == "entire_clip"
    assert result.feedback["practice_suggestions"] == []
