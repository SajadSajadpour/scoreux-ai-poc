"""Explicit synthetic motion fixtures, never production or real validation footage."""

from types import SimpleNamespace
import pytest
from scoreux.schema import Config, Landmark, ProjectedMeasurement
from scoreux.phases import estimate_sequences
from scoreux.feedback import build_feedback
from scoreux.review import build_review


def sequence():
    obs = []
    for i in range(61):
        t = i * 0.05
        left = (
            -0.7
            if t < 0.5
            else min(0.9, -0.7 + (t - 0.5) * 4)
            if t < 1.4
            else max(-0.7, 0.9 - (t - 1.4) * 4)
        )
        right = (
            -0.8
            if t < 1.5
            else min(1, -0.8 + (t - 1.5) * 4.5)
            if t <= 1.9
            else max(-0.8, 1 - (t - 1.9) * 4)
        )
        p = [Landmark(x=0.5, y=0.5, visibility=1, presence=1) for _ in range(33)]
        for j, xy in {
            11: (0.4, 0.3),
            12: (0.6, 0.3),
            23: (0.4, 0.6),
            24: (0.6, 0.6),
            15: (0.4, 0.3 - left * 0.3),
            16: (0.6, 0.3 - right * 0.3),
        }.items():
            p[j] = Landmark(x=xy[0], y=xy[1], visibility=1, presence=1)
        bend = 45 - abs(t - 1.2) * 30 if t < 2 else 90
        elbow = 10 + 60 * t if t <= 1.5 else max(5, 100 - (t - 1.5) * 180)
        metrics = {
            k: ProjectedMeasurement(valid=True, value_deg=max(0, value))
            for k, value in [
                ("left_knee", bend),
                ("right_knee", bend),
                ("left_elbow", 10),
                ("right_elbow", elbow),
            ]
        }
        obs.append(
            SimpleNamespace(
                frame_index=i, timestamp_s=t, pose_count=1, landmarks=p, measurements=metrics
            )
        )
    return SimpleNamespace(
        observations=obs,
        config=Config(start_s=0, end_s=3),
        video=SimpleNamespace(width=1000, height=500, duration_s=3),
        app_version="synthetic-test-fixture",
        input_sha256="synthetic-test-fixture",
    )


def test_ordered_stages_use_loading_not_recovery_peak():
    r = sequence()
    events = estimate_sequences(r)
    assert len(events) == 1
    e = events[0]
    assert e["arm_side_estimate"] == "right"
    assert [p["label"] for p in e["stages"]] == [
        "Preparation",
        "Loading",
        "Upward swing",
        "Recovery",
    ]
    assert all(p["start_s"] < p["end_s"] and p["estimated"] for p in e["stages"])
    assert all(a["end_s"] <= b["start_s"] for a, b in zip(e["stages"], e["stages"][1:]))
    assert e["contact"]["status"] == "unconfirmed"
    assert e["leg"]["loading"]["value_deg"] == pytest.approx(45)
    assert e["leg"]["loading"]["timestamp_s"] == pytest.approx(1.2)
    review = build_review(r, build_feedback(r))
    assert review["observations"][0]["value_deg"] == pytest.approx(45)
    assert "Provisional" in review["practice"]["context"]


def test_incomplete_or_static_motion_abstains():
    r = sequence()
    r.observations = r.observations[:39]
    assert not estimate_sequences(r)
    r = sequence()
    for o in r.observations:
        o.landmarks[15].y = 0.1
        o.landmarks[16].y = 0.1
    assert not estimate_sequences(r)


def test_missing_landmarks_do_not_bridge_stage_sequence():
    r = sequence()
    for o in r.observations:
        if 1.5 <= o.timestamp_s <= 1.8:
            o.landmarks = []
            o.pose_count = 0
    assert not estimate_sequences(r)


def test_invalid_loading_measurements_are_withheld():
    r = sequence()
    for o in r.observations:
        for key in ["left_knee", "right_knee"]:
            o.measurements[key] = ProjectedMeasurement(valid=False, reasons=["low_visibility"])
    e = estimate_sequences(r)[0]
    assert e["leg"] is None
    report = build_review(r, build_feedback(r))
    assert not any(
        f.get("metric", "") in ("left_knee", "right_knee") for f in report["observations"]
    )
