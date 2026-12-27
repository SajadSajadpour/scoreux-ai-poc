from pathlib import Path
from types import SimpleNamespace
from scoreux.feedback import build_feedback
from scoreux.schema import Config, Landmark


def example(overhead=False, synthetic=False):
    cfg = Config(
        start_s=0,
        end_s=1,
        segment_selection="automatic_full_clip",
        clip_role="synthetic_test" if synthetic else "development",
    )
    obs = []
    for i in range(10):
        points = [Landmark(x=0.5, y=0.5, visibility=1, presence=1) for _ in range(33)]
        points[15].y = 0.1 if overhead else 0.8
        obs.append(
            SimpleNamespace(
                frame_index=i, timestamp_s=i / 25, landmarks=points, pose_count=1, measurements={}
            )
        )
    return SimpleNamespace(observations=obs, config=cfg, video=SimpleNamespace(duration_s=0.4))


def test_automatic_full_length_config():
    assert Config(start_s=0, end_s=120, segment_selection="automatic_full_clip")


def test_no_stroke_claim_on_unknown():
    f = build_feedback(example())
    assert f["stroke"]["label"] == "Stroke not identified"
    assert f["practice_suggestions"] == []
    assert not f["stroke"]["evidence"]


def test_sustained_overhead_is_only_provisional():
    f = build_feedback(example(overhead=True))
    assert "possible" in f["stroke"]["label"]
    assert f["stroke"]["evidence"][0]["frame_index"] == 4
    assert all(
        "not a detected fault" in t["text"] or "does not establish" in t["text"]
        for t in f["practice_suggestions"]
    )


def test_synthetic_never_coaching():
    f = build_feedback(example(overhead=True, synthetic=True))
    assert not f["practice_suggestions"] and not f["resources"]


def test_cached_auto_result_has_consistent_absolute_path(tmp_path, monkeypatch):
    from scoreux import __version__
    from scoreux.automatic import analyze_entire_clip
    from scoreux.model import sha256

    path = tmp_path / "video.mp4"
    path.write_bytes(b"cache test input")
    root = tmp_path / "results"
    folder = root / "completed"
    folder.mkdir(parents=True)
    result = SimpleNamespace(
        input_sha256=sha256(path),
        app_version=__version__,
        config=Config(start_s=0, end_s=1, segment_selection="automatic_full_clip"),
        video=SimpleNamespace(duration_s=1),
        model={"sha256": "model"},
    )
    monkeypatch.setattr("scoreux.automatic.metadata", lambda _: {"sha256": "model"})
    monkeypatch.setattr("scoreux.automatic.load_result", lambda _: result)
    monkeypatch.chdir(tmp_path)
    assert analyze_entire_clip(Path("video.mp4"), Path("results")) == folder.resolve()
