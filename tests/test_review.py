from types import SimpleNamespace
from scoreux.feedback import build_feedback
from scoreux.review import build_review, review_text
from scoreux.schema import Config, Landmark, ProjectedMeasurement


def result(weak=False, synthetic=False):
    points = [Landmark(x=0.5, y=0.5, visibility=1, presence=1) for _ in range(33)]
    points[15].y = 0.1
    obs = []
    for i in range(10):
        obs.append(
            SimpleNamespace(
                frame_index=i,
                timestamp_s=i / 25,
                landmarks=points,
                pose_count=1,
                measurements={
                    "left_knee": ProjectedMeasurement(valid=True, value_deg=float(i * 5)),
                    "right_knee": ProjectedMeasurement(valid=False, reasons=["low_visibility"])
                    if weak
                    else ProjectedMeasurement(valid=True, value_deg=90),
                    "left_elbow": ProjectedMeasurement(valid=True, value_deg=30),
                    "right_elbow": ProjectedMeasurement(valid=False, reasons=["low_visibility"]),
                },
            )
        )
    return SimpleNamespace(
        config=Config(
            start_s=0, end_s=1, clip_role="synthetic_test" if synthetic else "development"
        ),
        observations=obs,
        video=SimpleNamespace(duration_s=0.4, width=1000, height=500),
        app_version="test",
        input_sha256="test",
    )


def test_no_complete_sequence_does_not_report_whole_clip_maximum():
    r = result(weak=True)
    report = build_review(r, build_feedback(r))
    assert report["selected_sequence"] is None
    assert len(report["observations"]) == 1
    assert all(f.get("metric") is None for f in report["observations"])
    assert "complete" in review_text(report)


def test_unreliable_sides_never_generate_numbers():
    r = result(weak=True)
    report = build_review(r, build_feedback(r))
    assert not any(f.get("metric") == "right_knee" for f in report["observations"])
    assert "Right knee" in report["tracking_note"]


def test_synthetic_does_not_generate_movement_findings():
    r = result(synthetic=True)
    report = build_review(r, build_feedback(r))
    assert report["observations"] == [] and report["highlight"] is None
    assert report["practice"]["source"] is None


def test_unresolved_stages_do_not_blame_player_or_recording_when_tracking_exists():
    r = result()
    feedback = build_feedback(r)
    for m in feedback["measurements"]:
        m["coverage"] = 1
    report = build_review(r, feedback)
    assert report["selected_sequence"] is None
    assert report["headline"] == "Body tracked; movement stages unresolved"
    assert "analysis limitation" in report["summary"]
    assert "do not change technique" in report["practice"]["cue"]
